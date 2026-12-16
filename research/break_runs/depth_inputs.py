"""Build historical offensive depth features from the audited UFA events and Shown Space.
Run outcome_extensions.py from the same folder to reproduce. No network or database writes.
"""
from collections import Counter, defaultdict, deque
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
import json
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DB = HERE.parents[1] / 'data/database-exports/2026-10-12'
DATA = HERE / 'artifacts'
POINTS = DATA / 'followup_points.json'
DECISIONS = DATA / 'followup_decision_points.csv'
WEATHER = HERE / 'wind/game_wind.csv'
THROWS = DB / 'throws.csv'
ATTEMPT = {18, 19, 20, 22, 23, 24}
get_json = lambda path: json.loads(path.read_text())


def digest(path):
    with path.open('rb') as f:
        return sha256(f.read()).hexdigest()


def raw_game(g, audit):
    folder = HERE.parent/'dead_disc_study/raw_events' if g.startswith('2026') else DATA/'historical_raw'
    buf = (folder/(g+'.json')).read_bytes()
    assert sha256(buf).hexdigest() == audit['source_audits'][g[:4]]['verified_raw_hashes'][g]
    return json.loads(buf)['data']


def prior_pass_values(games):
    assert digest(THROWS) == get_json(DB/'manifest.json')['tables']['throws']['sha256']
    use = ['GameID','source_side','source_side_idx','source_event_type','Thrower','Receiver','aec','game_quarter']
    tab = pd.read_csv(THROWS, usecols=use, low_memory=False)
    tab = tab.loc[tab.GameID.isin(games) & tab.game_quarter.le(4),use[:-1]]
    assert not tab.duplicated(use[:3]).any()
    return {tuple(row[:3]):row[3:] for row in tab.itertuples(index=False,name=None)}


def first_possession(p, log, values, audit):
    """Match the first possession to the export by game, stream, index, event type and actors.
    Return credit to actual starters only. Require a complete, traceable opening possession.
    """
    side = p['receiver']
    team = p[side]
    events = log[side+'Events']
    line = set(team['start_line'] or [])
    invalid = set()
    if len(line)!=7:
        invalid.add('unknown_lineup')
    credit = Counter()
    y = np.nan
    seen = False
    for idx in range(team['start_idx']+1,team['end_idx']+1):
        e=events[idx]
        k=e['type']
        if k in {3,5,25} and set(e.get('line') or [])!=line:
            invalid.add('changed_or_unknown_lineup')
        if k==21:
            invalid.add('unscored_action')
            break
        if k not in ATTEMPT:
            continue
        if not seen:
            seen=True
            if k!=24 and e.get('throwerY') is not None and 0<=float(e['throwerY'])<=120:
                y=float(e['throwerY'])
        key=(p['game'],side,idx)
        stats=values.get(key)
        t,r=e.get('thrower'),e.get('receiver')
        if stats is None:
            invalid.add('no_throw_match')
        elif stats[0]!=k or stats[1]!=t or (k in (18,19,20) and stats[2]!=r):
            invalid.add('unmatched_actor_or_type')
        elif not np.isfinite(stats[3]):
            invalid.add('missing_aec')
        elif (k!=20 and t not in line) or (k in (18,19,20) and r not in line):
            invalid.add('actor_outside_lineup')
        else:
            if k!=20:
                credit[t]+=stats[3]
            if k in (18,19,20):
                credit[r]+=stats[3]
        if k!=18:
            break
    if not seen:
        invalid.add('no_attempt')
    audit.update(invalid)
    return y, None if invalid else credit


def read_sources():
    audit=get_json(HERE/'followup_audit.json')
    assert digest(DECISIONS)==audit['decision_rows_sha256']
    f=pd.read_csv(DECISIONS,low_memory=False)
    assert f.point_id.is_unique and len(f)==32392 and f.game.nunique()==821
    pts=defaultdict(list)
    for p in get_json(POINTS):
        if p['outcome']=='goal':
            pts[p['game']].append(p)
    assert set(pts)==set(f.game)
    values=prior_pass_values(set(pts))
    bad=Counter()
    features=[]
    performances=defaultdict(lambda:defaultdict(lambda:np.zeros(3)))
    participants=defaultdict(set)
    point_ids=set()
    for g,game in sorted(pts.items()):
        logs=raw_game(g,audit)
        for p in game:
            assert p['point_id'] not in point_ids
            point_ids.add(p['point_id'])
            for s in ('home','away'):
                participants[g,p[s+'_team']].update(p[s]['start_line'] or [])
            r=p['receiver']
            y,c=first_possession(p,logs,values,bad)
            offense=p[r+'_team']
            if c is not None:
                for player in p[r]['start_line']:
                    performances[g,offense][player]+=(1,c[player],1-p['break'])
            features.append(dict(point_id=p['point_id'],home=1.*(r=='home'),
                                 first_y=y,turn=int(p[r+'_losses']>=1),gradeable=c is not None,
                                 between=p['between_timeout'],end7=p[r]['end_line'],open7=p[r]['start_line']))
    assert point_ids==set(f.point_id) and set(performances)==set(participants)
    f=f.merge(pd.DataFrame(features),on='point_id',validate='1:1')
    assert (f['break']<=f.turn).all() and (f.hold+f['break']==1).all()
    end=f.set_index('point_id').end7.to_dict()
    f['prior7']=f.previous_point_id.map(end)
    check=f.loc[f.prior_breaks.isin([1,2]) & f.o_substitutions.notna()]
    assert all(7-len(set(x)&set(y))==n for x,y,n in zip(check.prior7,check.open7,check.o_substitutions))
    w=pd.read_csv(WEATHER).rename(columns={'game_id':'game'})
    assert set(w.game)==set(f.game) and w.game.is_unique
    f=f.merge(w[['game','weather_status','along_field_mph','across_field_mph']],on='game',validate='m:1')
    meta={'points':len(f),'games':len(pts),'graded':int(f.gradeable.sum()),'exclusions_overlapping':dict(bad),
          'graded_by_season':f.groupby('season').gradeable.agg(['size','sum']).to_dict('index'),
          'sha256':{p.name:digest(p) for p in [DECISIONS,WEATHER,THROWS,POINTS,HERE/'followup_audit.json']}}
    return f,performances,participants,meta

def group_days(performances):
    groups=defaultdict(list)
    for g,t in sorted(performances):
        groups[date.fromisoformat(g[:10])].append((g,t))
    return groups


def depth_by_date(performances,participants):
    """Pregame profiles. No use of current or future lineups or results to classify a player.
    Evaluate the previous game's participation proxy separately, after freezing the predictors.
    """
    windows=deque()
    totals=defaultdict(lambda:np.zeros(3))
    league=np.zeros(3)
    recent={}
    depth=[]
    pools={}
    later=defaultdict(lambda:np.zeros(3))
    availability=Counter()
    for day,gt in sorted(group_days(performances).items()):
        while windows and windows[0][0]<day-timedelta(days=365):
            _,expired=windows.popleft()
            for player,counts in expired.items():
                totals[player]-=counts
                league-=counts
        threshold=league[1:]/league[0] if league[0] else np.zeros(2)
        today=[]
        for game,team in gt:
            def classification(player,minimum=10):
                n,a,h=totals[player]
                if n<minimum:
                    return None
                return (int(a/n>threshold[0]),int(h/n>threshold[1]))
            # Independently score subsequent player-starts under both classifications.
            for player,counts in performances[game,team].items():
                k=classification(player)
                if k is not None:
                    later[k]+=counts
            prev=recent.get((team,game[:4]))
            if prev:
                assert prev[:10]<game[:10]
                pool=participants[prev,team]
                record=dict(game=game,receiving_team=team,pool_size=len(pool),prev_game=prev)
                buckets={}
                for min_n in [10,20]:
                    evaluated={p:classification(p,min_n) for p in pool}
                    qualified={p:z for p,z in evaluated.items() if z is not None}
                    aec={p for p,z in qualified.items() if z[0]}
                    holds={p for p,z in qualified.items() if z[1]}
                    suff='' if min_n==10 else '20'
                    buckets.update({'rated'+suff:set(qualified),'good'+suff:aec,
                                    'both'+suff:aec&holds,'holds'+suff:holds})
                record.update({k:len(v) for k,v in buckets.items()})
                pools[game,team]=buckets
                depth.append(record)
                for var,s in buckets.items():
                    availability[var+'Total']+=len(s)
                    availability[var+'Appeared']+=len(s & participants[game,team])
                availability['allTotal']+=len(pool)
                availability['allAppeared']+=len(pool & participants[game,team])
            if (team,game[:4]) in recent:
                assert recent[team,game[:4]][:10]<game[:10]
            today.append((game,team))
        # Every game on the date must be evaluated before updating any player's history.
        for game,team in today:
            recent[team,game[:4]]=game
            perf=performances[game,team]
            windows.append((day,perf))
            for player,counts in perf.items():
                totals[player]+=counts
                league+=counts
    return (pd.DataFrame(depth),pools,
            {'next_game':{str(key):v.tolist() for key,v in later.items()},
             'subsequent_roster_overlap':dict(availability)})


def lineup_data(f,perf,participants):
    from presentation_regressions import pregame_history
    base=f.loc[f.prior_breaks.isin([1,2]) & f.history_no_timeout & f.o_substitutions.notna() & ~f.between].copy()
    depth,pools,validation=depth_by_date(perf,participants)
    h=pregame_history(f)
    base=base.merge(h[['game','team','form_o','depth']].rename(columns={'team':'receiving_team','depth':'rotation'}),
                    on=['game','receiving_team'],validate='m:1')
    base=base.merge(h[['game','team','form_d']].rename(columns={'team':'pulling_team'}),
                    on=['game','pulling_team'],validate='m:1')
    base=base.merge(depth,on=['game','receiving_team'],how='left',validate='m:1')
    for key in ['good','rated','both']:
        base['reserve_'+key]=[len(pools[g,t][key]-set(line)) if (g,t) in pools else np.nan
                               for g,t,line in zip(base.game,base.receiving_team,base.prior7)]
    assert len(base)==5871
    broad=base.dropna(subset=['prior_point_seconds','prior_total_throws','prior_possessions','elapsed',
                                  'score_margin_receiving','form_o','form_d','rotation'])
    assert len(broad)==3376 and not broad.rated.isna().any()
    known=broad[broad.weather_status.isin(['indoor','outdoor_matched'])].copy()
    assert len(known)==2475 and known.game.nunique()==467
    assert known[['along_field_mph','across_field_mph']].notna().all().all()
    return known,broad,validation

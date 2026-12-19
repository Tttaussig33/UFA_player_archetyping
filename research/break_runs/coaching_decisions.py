"""Reproduce the revised break-run analysis with the audited local inputs.

Run from the repository root with
    .venv/bin/python research/break_runs/coaching_decisions.py
Print aggregate JSON only. No writes or network calls. All contrasts are in
percentage points. Comparisons describe observed decisions, not treatment effects.
"""
import json
import numpy as np
import pandas as pd

from depth_inputs import HERE, POINTS, WEATHER, depth_by_date, read_sources, raw_game
from followup_stats import add_holm, wald
from outcome_extensions import contrast, evaluate, lineup_design, sensitivity
from presentation_regressions import fit, indicators, pregame_history

CATEGORIES = ['none', 'partial', 'full']
SITUATIONS = ['throws', 'possessions', 'skilled', 'minutes']


def summarize(z):
    return {'points': len(z), 'games': z.game.nunique(),
            'team_games': len(z.drop_duplicates(['game', 'receiving_team']))}


def lineup_coverage(z):
    assert z[['prior_total_throws','prior_possessions']].notna().all().all()
    return {**summarize(z), 'lineups': int(z.o_substitutions.notna().sum()),
            'previous_missing': int(z.prior7.isna().sum()), 'next_missing': int(z.open7.isna().sum()),
            'both_workload_counts': len(z)}


def build_design(f, perf, participants):
    """Form measured before today, plus deliberately retrospective alternatives."""
    hist = pregame_history(f)
    seasons = hist.groupby(['season', 'team'])
    for side in ('o', 'd'):
        sums = hist['sum_'+side]
        sizes = hist['size_'+side]
        hist['other_'+side] = ((seasons['sum_'+side].transform('sum') - sums) /
                               (seasons['size_'+side].transform('sum') - sizes))
    r = hist.rotation
    hist['other_rotation'] = ((seasons.rotation.transform('sum') - r.fillna(0)) /
                              (seasons.rotation.transform('count') - r.notna()).replace(0, np.nan))
    depth, pools, _ = depth_by_date(perf, participants)
    # Reinitialize player histories and league benchmarks every January.
    seasonal = pd.concat([depth_by_date(
        {k: values for k, values in perf.items() if k[0][:4] == year}, participants)[0]
        for year in sorted({g[:4] for g, _ in perf})], ignore_index=True)
    depth = depth.merge(seasonal[['game','receiving_team','rated','good']].rename(
        columns={'rated':'season_rated','good':'season_good'}),
        on=['game','receiving_team'], validate='1:1')
    z = f[f.prior_breaks.isin([1, 2])].copy()
    for side, team, cols in [('o', 'receiving_team', ['depth','other_rotation']),
                             ('d', 'pulling_team', [])]:
        table = hist[['game','team','form_'+side,'other_'+side]+cols].rename(
            columns={'team':team,'depth':'rotation'})
        z = z.merge(table, on=['game',team], how='left', validate='m:1')
    z = z.merge(depth, on=['game','receiving_team'], how='left', validate='m:1')
    z['reserve_good'] = [len(pools[g,t]['good'] - set(line)) if (g,t) in pools and line else np.nan
                         for g,t,line in zip(z.game,z.receiving_team,z.prior7)]
    z['reserve_rated'] = [len(pools[g,t]['rated'] - set(line)) if (g,t) in pools and line else np.nan
                          for g,t,line in zip(z.game,z.receiving_team,z.prior7)]
    assert z.point_id.is_unique and len(z) == f.prior_breaks.isin([1,2]).sum()
    assert (z.dropna(subset=['prev_game']).prev_game.str[:10] <
            z.dropna(subset=['prev_game']).game.str[:10]).all()
    return z, pools


def eligible(z, weather=True):
    fields = ['o_substitutions','prior_total_throws','prior_possessions','elapsed',
              'score_margin_receiving','form_o','form_d','rotation','rated','good']
    if weather:
        fields += ['along_field_mph','across_field_mph']
        z = z[z.weather_status.isin(['indoor','outdoor_matched'])]
    return z.dropna(subset=fields).copy()


def design(z, weather=True, skill='good', group=False):
    return lineup_design(z, skill, weather, group, duration=False)


def predict_at_means(model, data, num, fx, replacements):
    """Standardized mean with a game-clustered interval, conditional on the design."""
    x = pd.concat([pd.DataFrame({'intercept':1., **num}, index=data.index),
                   indicators(data,fx)],axis=1)[model[3]]
    weights = x.mean().to_dict()
    assert set(replacements) <= set(weights)
    weights.update(replacements)
    c = contrast(model,weights,'predicted rate')
    return {'rate':c['estimate'],'ci95':c['ci95']}


def exact(z, weather=True, skill='good', group=False):
    keys, cat, num, fx = design(z, weather, skill, group)
    model = fit(z,'hold',num,fx)
    result = evaluate(model, z, keys, cat)
    for rate in result['rates']:
        replacements = {'sub'+k:float(k==rate['changes']) for k in keys[1:]}
        pred = predict_at_means(model,z,num,fx,replacements)
        assert np.isclose(pred['rate'],rate['standardized_pct'])
        rate['ci95'] = pred['ci95']
    for r in result['rates']:
        assert r['n'] > 0
    return result


def decision_design(z, **opts):
    keys, cat, num, fx = design(z, **opts)
    for k in keys[1:]:
        del num['sub'+k]
    group = cat.map(lambda k: 'none' if k == '0' else 'full' if k == '7' else 'partial')
    # The full change is the reference. The partial group represents the observed
    # mixture of changes from one through six, not an optimal count.
    for c in ['none','partial']:
        num[c] = group.eq(c).astype(float)
    return group, num, fx


def policy(z, **opts):
    group, num, fx = decision_design(z, **opts)
    model = fit(z,'hold',num,fx)
    b = dict(zip(model[3],model[0]))
    base = z.hold.mean() - sum(b[c] * num[c].mean() for c in ['none','partial'])
    comparisons = add_holm([contrast(model,w,name) for w,name in [
        ({'partial':1},'partial vs full'),({'none':1},'none vs full'),
        ({'partial':1,'none':-1},'partial vs none')]])
    parts, unchanged, component_rates = {}, {}, {}
    for name,y in [('clean',1-z.turn),('recovered',z.turn*z.hold)]:
        sub = fit(z.assign(part=y),'part',num,fx)
        coeff = dict(zip(sub[3], sub[0]))
        ref = y.mean() - sum(coeff[c] * num[c].mean() for c in ['none','partial'])
        component_rates[name] = {c: 100 * (ref + coeff.get(c, 0.)) for c in CATEGORIES}
        parts[name] = contrast(sub,{'partial':1},name)
        unchanged[name] = contrast(sub,{'none':1},name)
    assert abs(sum(r['estimate'] for r in parts.values()) - comparisons[0]['estimate']) < 1e-6
    assert abs(sum(r['estimate'] for r in unchanged.values()) - comparisons[1]['estimate']) < 1e-6
    for c in CATEGORIES:
        assert np.isclose(sum(v[c] for v in component_rates.values()), 100*(base+b.get(c,0.)))
    return {**summarize(z), 'comparisons':comparisons, 'hold_parts':parts,
            'unchanged_vs_full_parts':unchanged, 'component_rates':component_rates,
            'counts_joint':wald(model[0],model[1],[model[3].index(v) for v in ['throws','possessions']],model[2]['df']),
            'rates':{c:{'points':int(group.eq(c).sum()), 'holds':int(z.hold[group.eq(c)].sum()),
                        'adjusted':100*(base+b.get(c,0.)),
                        'ci95':predict_at_means(model,z,num,fx,
                          {k:float(c==k) for k in ['none','partial']})['ci95']} for c in CATEGORIES},
            'workload':{x:contrast(model,{x:1},x) for x in ['throws','possessions']}}


def decisions_by_context(z, fields=SITUATIONS):
    """One interaction at a time. Model other controls at their sample means.
    Use two observed workload/depth values per comparison, never search cutoffs.
    """
    results = {}
    for field in fields:
        group, num, fx = decision_design(z)
        if field == 'seconds':
            num[field] = z.prior_point_seconds / 60
        x = num[field]
        # Two versus four possessions compare scoring on the first versus next try.
        # For discrete quantities use observed percentiles, not fractional counts.
        vals = [np.log(3),np.log(5)] if field=='possessions' else [
            float(x.quantile(q, interpolation='nearest')) for q in (.25,.75)]
        for g in ['partial','none']:
            num['by_'+g] = num[g]*(x-x.mean())
        model = fit(z,'hold',num,fx)
        b, cov, diag, names = model
        test = wald(b,cov,[names.index('by_'+g) for g in ['partial','none']],diag['df'])
        base = z.hold.mean() - sum(b[names.index(n)] * num[n].mean()
                for n in ['none','partial','by_none','by_partial'])
        scenarios = []
        for val in vals:
            dx = float(val-x.mean())
            full = 100*(base+b[names.index(field)]*dx)
            partial = contrast(model,{'partial':1,'by_partial':dx},'partial vs full')
            none = contrast(model,{'none':1,'by_none':dx},'none vs full')
            value = np.expm1(val) if field in ('throws','possessions') else val
            if field in ('minutes','seconds'):
                value *= 60
            contrasts = [partial,none,contrast(model,{'none':1,'partial':-1,
                'by_none':dx,'by_partial':-dx},'none vs partial')]
            pred = {}
            for name in CATEGORIES:
                terms={field:val}
                for action in ('none','partial'):
                    terms[action]=float(name==action)
                    terms['by_'+action]=terms[action]*dx
                pred[name]=predict_at_means(model,z,num,fx,terms)
            assert np.allclose([pred[k]['rate'] for k in CATEGORIES],
                [full+none['estimate'],full+partial['estimate'],full])
            scenarios.append(dict(value=float(value), full=full, partial=full+partial['estimate'],
                             none=full+none['estimate'], difference=partial, predictions=pred,
                             comparisons=contrasts))
        diff = contrast(model,{'by_partial':float(vals[1]-vals[0])},'change in gap')
        results[field] = {'test':test,'predictions':scenarios,'difference_in_differences':diff}
    add_holm([item['test'] for item in results.values()])
    add_holm([item['difference_in_differences'] for item in results.values()])
    add_holm([c for group in results.values() for row in group['predictions']
              for c in row['comparisons']])
    return results


def within_game_policy(z, *, unchanged=False):
    """Compare a partial change or an unchanged lineup with a full change within a team and game."""
    from followup_stats import fit_cluster_ols
    keep = z.o_substitutions.isin([0, 7]) if unchanged else z.o_substitutions.gt(0)
    label = 'none vs full' if unchanged else 'partial vs full'
    d = z[keep].copy()
    d['retain'] = d.o_substitutions.lt(7).astype(float)
    d = d.loc[d.groupby(['game','receiving_team']).retain.transform('nunique').eq(2)].copy()
    group = d.groupby(['game','receiving_team']).ngroup()
    _, num, _ = decision_design(d)
    num['retain'] = d.retain
    x = pd.DataFrame({k:num[k] for k in ('retain','minutes','score','throws','possessions')})
    x = pd.concat([x,pd.get_dummies(d.quarter,prefix='q',drop_first=True,dtype=float)],axis=1)
    xx = x - x.groupby(group).transform('mean')
    y = d.hold - d.hold.groupby(group).transform('mean')
    b,c,diag = fit_cluster_ols(xx,y,d.game)
    assert diag['rank']==len(xx.columns)
    c *= (len(d)-diag['rank']) / (len(d)-diag['rank']-group.nunique())
    full = d.hold.mean() - b[0]*d.retain.mean()
    return {**summarize(d), 'rates':{'retain':100*(full+b[0]),'full':100*full},
            'difference':contrast((b,c,diag,list(xx.columns)),{'retain':1},label),
            'holds':d.groupby('retain').hold.agg(['sum','size']).to_dict('index')}



def within_game_score(z):
    """Compare the same receiving team within the same game in both score states.
    Absorb receiving-team by game effects. Restrict to cells with both states.
    Account for absorbed parameters in the finite-sample adjustment.
    """
    from followup_stats import fit_cluster_ols
    d = z.assign(behind=z.score_margin_receiving.lt(0).astype(float))
    group = ['game','receiving_team']
    d = d.loc[d.groupby(group).behind.transform('nunique').eq(2)].copy()
    x = pd.DataFrame({'behind':d.behind,'elapsed':d.elapsed/60})
    x = pd.concat([x,pd.get_dummies(d.quarter,prefix='q',drop_first=True,dtype=float)],axis=1)
    cell = d.groupby(group).ngroup()
    xx = x - x.groupby(cell).transform('mean')
    y = d['break'] - d['break'].groupby(cell).transform('mean')
    b,c,diag = fit_cluster_ols(xx,y,d.game)
    assert diag['rank']==len(xx.columns)
    c *= (len(d)-diag['rank']) / (len(d)-diag['rank']-cell.nunique())
    return {**summarize(d),'difference':contrast((b,c,diag,list(xx.columns)),{'behind':1},'trailing'),
            'scores':d.groupby('behind')['break'].agg(['sum','size']).to_dict('index')}



def rated_at_pull(perf):
    """Offensive ability proxy for actual defenders, regardless of prior roster."""
    from collections import defaultdict,deque
    from datetime import timedelta
    from depth_inputs import group_days
    history = defaultdict(lambda: np.zeros(3))
    league = np.zeros(3)
    queue = deque()
    snapshots = {}
    for day, matches in sorted(group_days(perf).items()):
        while queue and queue[0][0] < day - timedelta(days=365):
            _, previous = queue.popleft()
            for player, nums in previous.items():
                history[player] -= nums
                league -= nums
        rated = {p for p,v in history.items() if v[0] >= 10}
        good = {p for p in rated if history[p][1]/history[p][0] > league[1]/league[0]}
        for g,t in matches:
            snapshots[g] = (rated,good)
        for g,t in matches:
            queue.append((day,perf[g,t]))
            for p,v in perf[g,t].items():
                history[p] += v
                league += v
    return snapshots


def defense(z, perf, pools, participants):
    """An increase in known offensive production is one proxy for stacking.
    It cannot reveal intent, defensive skill or all available players.
    """
    snapshots = rated_at_pull(perf)
    pts = {p['point_id']:p for p in json.loads(POINTS.read_text()) if p['outcome']=='goal'}
    d = z.dropna(subset=['d_substitutions']).copy()
    counts = []
    for p in d.itertuples():
        before,now = pts[p.previous_point_id],pts[p.point_id]
        assert before['puller']==now['puller'] and before['game']==now['game']
        old = set(before[before['puller']]['end_line'])
        new = set(now[now['puller']]['start_line'])
        assert len(old)==len(new)==7 and len(new-old)==p.d_substitutions
        rated, good = snapshots[p.game]
        roster = participants[p.prev_game,p.receiving_team]
        assert good & roster == pools[p.game,p.receiving_team]['good']
        counts.append([len(old & good),len(new & good),len(old & rated),len(new & rated)])
    d[['old_good','new_good','old_rated','new_rated']] = counts
    d['difference'] = np.sign(d.new_good - d.old_good)
    _,_,num,fx = design(d)
    num.update(more=d.difference.eq(1).astype(float), fewer=d.difference.eq(-1).astype(float),
               prior_good=d.old_good,prior_rated=d.old_rated,current_rated=d.new_rated,
               defensive_changes=d.d_substitutions)
    result = {**summarize(d),'counts':d.groupby('difference')['break'].agg(['sum','size']).to_dict('index')}
    result['rates']={}
    for y in ['break','turn']:
        model = fit(d,y,num,fx)
        result['rates'][y]={label:predict_at_means(model,d,num,fx,
                              {k:float(k==label) for k in ['more','fewer']})
                           for label in ['more','same','fewer']}
        result[y] = [contrast(model,{name:1},name+' vs same') for name in ['more','fewer']]
    add_holm(result['break'] + result['turn'])
    # Conditional conversion is descriptive of a selected subset. Never
    # interpret it as the causal effect of the defense's decision.
    turnover = d[d.turn.eq(1)]
    conv = {k:v.loc[turnover.index] for k,v in num.items()}
    mod = fit(turnover,'break',conv,fx)
    result['conversion'] = {**summarize(turnover),
        'rates':{label:predict_at_means(mod,turnover,conv,fx,
                    {k:float(k==label) for k in ['more','fewer']})
                 for label in ['more','same','fewer']},
        'more_vs_same':contrast(mod,{'more':1},'more vs same')}
    # Restrict the comparison to lineups that actually changed and could
    # add an above-average player. An increase is impossible with no subs.
    changed = d.loc[d.d_substitutions.gt(0) & d.old_good.lt(7)].copy()
    num2 = {k:v.loc[changed.index] for k,v in num.items()}
    model = fit(changed,'break',num2,fx)
    result['changed_only']={**summarize(changed),
        'more_vs_same':contrast(model,{'more':1},'more vs same')}
    return result



def score_models(z):
    """Keep the same score indicator throughout. Never simultaneously condition
    on the numerical margin, since it already defines that indicator.
    """
    d = z.dropna(subset=['form_o','form_d','rated','good','rotation']).copy()
    nums = {'behind':d.score_margin_receiving.lt(0).astype(float),'elapsed':d.elapsed/60,
            'home':d.home,'offense':d.form_o,'opponent':d.form_d,'rotation':d.rotation,
            'eligible':d.rated,'skilled':d.good}
    fixed = ['quarter','season','receiving_team','pulling_team']
    model = fit(d,'break',nums,fixed)
    p = fit(d,'break',{'behind':nums['behind']},['season'])
    return {**summarize(d),'rates':{k:predict_at_means(model,d,nums,fixed,{'behind':flag})
            for k,flag in [('behind',1),('tied_or_ahead',0)]},'with_season':contrast(p,{'behind':1},'trailing'),
            'adjusted':contrast(model,{'behind':1},'trailing'),
            'within_game':within_game_score(d)}


def conditional_support(z):
    """Describe actual decisions underlying model contrasts."""
    z = z.copy()
    z['category'] = np.select([z.o_substitutions.eq(0),z.o_substitutions.eq(7)],
                              ['none','full'],default='partial')
    g = z.groupby(['receiving_team','game']).category.agg(set)
    paired = sum({'partial','full'}.issubset(c) for c in g)
    no_full = sum({'none','full'}.issubset(c) for c in g)
    summary = {'with_partial_and_full':paired, 'with_none_and_full':no_full}
    for k,x in {'throws':z.prior_total_throws,'depth':z.good,
                'possessions':z.prior_possessions,'clock':720-z.elapsed}.items():
        cuts = x.quantile([.25,.75],interpolation='nearest').to_list()
        if k=='possessions':
            cuts=[2,4]
        summary[k] = {'values':cuts,'low':z.loc[x.le(cuts[0])].category.value_counts().to_dict(),
                      'high':z.loc[x.ge(cuts[1])].category.value_counts().to_dict()}
    return summary



def timeout_summary(f):
    """Differentiate an explicit between-point event from a timeout within play.

    UFA game events: 3/5 are midpoint timeouts for own/opposing team. Use
    the offense's own log for the main count and check the opposing log.
    Absence of a between-point marker is not evidence of no actual calls.
    """
    audit = json.loads((HERE/'followup_audit.json').read_text())
    points = {p['point_id']:p for p in json.loads(POINTS.read_text())}
    z = f[f.prior_breaks.ge(1)]
    explicit, records = 0, []
    for game, g in z.groupby('game'):
        raw = raw_game(game,audit)
        for side in ['home','away']:
            explicit += sum(e['type'] in (4,6) for e in raw[side+'Events'])
        for row in g.itertuples():
            p, prev = points[row.point_id], points[row.previous_point_id]
            o, d = p['receiver'], p['puller']
            assert prev['break'] and prev['receiver'] == o and p['quarter']==prev['quarter']
            events = {}
            gap = False
            for side in (o,d):
                stream = raw[side+'Events']
                start, end = p[side]['start_idx'], p[side]['end_idx']
                gap |= any(e['type'] in {3,4,5,6}
                           for e in stream[prev[side]['end_idx']+1:start])
                events[side] = [e['type'] for e in stream[start:end+1]]
            own = 3 in events[o]
            reported = 5 in events[d]
            assert bool({3,5}.intersection(events[o]+events[d])) == p['timeout']
            records.append(dict(stage=int(row.prior_breaks), game=game,
                                offense=own, both_logs=own and reported,
                                either_log=own or reported, between=gap,
                                before_offensive_action=events[o][1]==3, any_team=p['timeout']))
    t = pd.DataFrame(records)
    assert len(t)==len(z) and explicit==0 and not t.between.any()
    output = {'games_reviewed':z.game.nunique(),'explicit_between_codes':explicit,
              'scope':'Scored next point in the same quarter. Calls within play per offense log. '
                      'Between-point incidence cannot be estimated.'}
    for name,g in [('one',t[t.stage==1]),('two',t[t.stage==2]),('three_plus',t[t.stage>=3]),
                   ('two_plus',t[t.stage>=2])]:
        output[name] = {'points':len(g), 'games':g.game.nunique(),
                        **{col:int(g[col].sum()) for col in t.columns[2:]}}
    assert output['two_plus']['points']==output['two']['points']+output['three_plus']['points']
    return output


def workload_and_depth(z):
    """Explore joint predictions at observed quartiles; no optimization over the data."""
    _, num, fx = decision_design(z)
    drivers = ['throws','skilled']
    extra = []
    for v in drivers:
        for k in ['none','partial']:
            key = k+'_'+v
            extra.append(key)
            num[key] = num[k]*(num[v]-num[v].mean())
    model = fit(z,'hold',num,fx)
    test = wald(model[0],model[1],[model[3].index(x) for x in extra],model[2]['df'])
    predictions = []
    for t in [.25,.75]:
        for s in [.25,.75]:
            values={v:num[v].quantile(q,interpolation='nearest') for v,q in zip(drivers,(t,s))}
            row = {'throws':int(round(np.expm1(values['throws']))),'depth':int(values['skilled'])}
            for name in CATEGORIES:
                at = dict(values)
                for k in ['none','partial']:
                    at[k] = float(name==k)
                    for v in drivers:
                        at[k+'_'+v] = at[k]*(values[v]-num[v].mean())
                row[name] = predict_at_means(model,z,num,fx,at)
            # Contrast the three actions at each fixed workload and depth, not
            # marginal confidence intervals. Keep this exploratory family separate.
            weights = {}
            for k in CATEGORIES:
                weights[k] = {h:float(h==k) for h in ('partial','none')}
                for h in ('partial','none'):
                    weights[k].update({h+'_'+v:weights[k][h]*(values[v]-num[v].mean()) for v in drivers})
            row['contrasts'] = []
            for a,b in [('none','partial'),('none','full'),('partial','full')]:
                diff = {k:w-weights[b][k] for k,w in weights[a].items()}
                c = contrast(model,diff,f'{a} vs {b}')
                assert np.isclose(c['estimate'],row[a]['rate']-row[b]['rate'])
                row['contrasts'].append(c)
            predictions.append(row)
    add_holm([c for row in predictions for c in row['contrasts']])
    return {'joint_test':test,'rates':predictions}


def analyze(f, perf, participants, meta):
    z,pools = build_design(f,perf,participants)
    strict = z[z.linked_no_timeout].copy()
    assert not (strict.current_timeout | strict.previous_timeout | ~strict.history_no_timeout).any()
    linked = strict[strict.prior_breaks.eq(1)]
    # The coach chooses the next starters at the pull. Include subsequent
    # timeouts in this outcome, but exclude timeouts in the first break or
    # recorded between the goal and the pull. Keep the former linked sample
    # and an exclusion through the next hold as retrospective checks.
    one = z[z.prior_breaks.eq(1) & z.history_no_timeout & ~z.between].copy()
    assert not one.previous_timeout.any()
    main = eligible(one)
    previous = eligible(linked)
    assert f.prior_breaks.gt(0).equals(f.first_broken_point_id.notna())
    assert main.previous_point_id.eq(main.first_broken_point_id).all()
    touched = set(f.loc[f.current_timeout, 'first_broken_point_id'].dropna())
    entire_run = previous[~previous.first_broken_point_id.isin(touched)]
    assert previous.loc[~previous.index.isin(entire_run.index), 'break'].eq(1).all()
    no_next = main[~main.current_timeout]
    # Require matching positive changes in both teams’ clocks. This is an
    # exploratory duration check, separate from the four original contexts.
    timed = main[main.prior_point_seconds.gt(0)].copy()
    assert all(i['game'][:4] == str(i['season']) for i in one[['game','season']].to_dict('records'))
    # A later in-point timeout and an earlier timeout before the first break
    # are distinct reasons why the legacy linked rule excludes a point.
    assert main.current_timeout.sum()==352 and len(no_next)-len(previous)==96
    assert len(linked)==4007 and len(previous)==2685
    assert set(previous.point_id) <= set(no_next.point_id) < set(main.point_id)
    assert len(one)==4721 and len(main)==3133
    w = pd.read_csv(WEATHER)
    assert w.game_id.is_unique and set(w.game_id)==set(f.game)
    indoor = w[w.weather_status.eq('indoor')]
    assert indoor.venue.isin(['Grand Park','Grand Park Events Center']).all() and indoor.game_id.str.endswith('-IND').all()
    assert (indoor[['along_field_mph','across_field_mph']]==0).all().all()
    teams = main.drop_duplicates(['game','receiving_team'])
    similar = teams[teams.rotation.between(9,10, inclusive='left')]
    d26 = one[one.season.eq(2026)]
    line26 = d26.dropna(subset=['o_substitutions'])
    other_strength = main.assign(form_o=main.other_o,form_d=main.other_d)
    season_only = main.assign(rated=main.season_rated,good=main.season_good)
    leave_all = other_strength.assign(rotation=main.other_rotation)
    no_weather = eligible(one,weather=False)
    samples = {'main':(main,{}), 'other_games':(other_strength,{}),
               'other_games_rotation':(leave_all,{}), 'this_season':(season_only,{}),
               'weather_omitted_same':(main,{'weather':False}),
               'weather_omitted_expanded':(no_weather,{'weather':False}),
               'linked_no_timeout':(previous,{}),'no_next_timeout':(no_next,{}),
               'entire_run_no_timeout':(entire_run,{}),
               'season_only_rated':(season_only[season_only.rated.gt(0)],{}),
               'depth_and_holds':(main,{'skill':'both'}),
               'depth_twenty':(main,{'skill':'good20'}),
               'reserve':(main,{'skill':'reserve_good'})}
    out = {'timeouts':timeout_summary(f), 'workload_and_depth':workload_and_depth(main),
           'methods': 'Exploratory associations. Lineups after exactly one break, no recorded timeout from '
                      'the start of that break to the next pull. Later timeouts retained. This changes '
                      'the primary lineup sample after earlier results were examined. The former linked '
                      'sample remains primary for descriptive break rates, score and wind. Linear probability models '
                      'with game-clustered errors. Exact counts use Holm over 28 contrasts, the three '
                      'broad policy contrasts use their own correction. Exploratory tests by context '
                      'correct jointly across four modifiers. Workload uses both teams’ combined throws '
                      'and possessions on the previous point. Profiles use pointwise intervals.',
           'sources':meta, 'lineup_coverage':lineup_coverage(one), '2026':lineup_coverage(d26),
           'indoor_games':len(indoor),'indoor_by_year':indoor.groupby(indoor.game_id.str[:4]).size().to_dict(),
           'indoor_opportunities':int(linked.weather_status.eq('indoor').sum()),
           'indoor_model_games':main[main.weather_status.eq('indoor')].game.nunique(),
           'sample':{'one_or_two_linked':summarize(strict),'with_history':summarize(no_weather),
                     'linked':summarize(previous),'later_timeout':summarize(main[main.current_timeout]),
                     'linked_coverage':lineup_coverage(linked),
                     'main':summarize(main),
                     'linked_one_or_two_eligible':summarize(eligible(strict))},
           'full_change_2026':line26.assign(full=line26.o_substitutions.eq(7)).groupby(
               'prior_total_throws_band').full.agg(['sum','size']).to_dict('index'),
           'rotation_9_to_under_10':{'team_games':len(similar),
               'at_most_four':int(similar.good.le(4).sum()),'at_least_eight':int(similar.good.ge(8).sum()),
               'depth_quartiles':similar.good.quantile([.25,.5,.75]).tolist()},
           'coverage':teams[['rated','good','season_rated','season_good','rotation']].quantile([.25,.5,.75]).to_dict(),
           'score_within_game':within_game_score(linked), 'score_models':score_models(linked),
           'duration_check':{**summarize(timed),**decisions_by_context(timed, ['seconds'])},
           'support':conditional_support(main),'within_game_policy':within_game_policy(main),
           'within_game_unchanged':within_game_policy(main,unchanged=True),
           'policy':{},'exact':{},'contexts':decisions_by_context(main),
           'defense':defense(main,perf,pools,participants),
           'grouped_linked_one_or_two':exact(eligible(strict),skill=None,group=True),
           'model_checks':sensitivity(main,duration=False)}
    for name,(data,opts) in samples.items():
        out['policy'][name] = policy(data,**opts)
        out['exact'][name] = exact(data,**opts)
    # Check the eight counts against the three decision groups.
    for group, counts in [('none',[0]),('partial',range(1,7)),('full',[7])]:
        r = out['policy']['main']['rates'][group]
        rows = [out['exact']['main']['rates'][i] for i in counts]
        assert r['points'] == sum(i['n'] for i in rows)
        assert r['holds'] == sum(i['holds'] for i in rows)
    assert out['timeouts']['games_reviewed']==f.game.nunique()
    assert out['timeouts']['one']['points']==int(f.prior_breaks.eq(1).sum())
    assert out['timeouts']['two_plus']['points']==int(f.prior_breaks.ge(2).sum())
    assert out['within_game_policy']['team_games'] == out['support']['with_partial_and_full']
    assert out['within_game_unchanged']['team_games'] == out['support']['with_none_and_full']
    return out


if __name__ == '__main__':
    print(json.dumps(analyze(*read_sources()), indent=2, allow_nan=False))

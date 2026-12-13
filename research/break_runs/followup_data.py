"""Audited multi-season point data for the December 7 research follow-up."""
from collections import Counter
import json
import math
import pandas as pd
from analyze import HERE, build_pairs, dump, sha
from describe_decisions import load_inputs, make_rows


def change_group(n):
    if pd.isna(n):
        return 'Unknown'
    return '0' if n == 0 else '1-3' if n <= 3 else '4-6' if n <= 6 else '7'


def compare_three(a, b, c):
    if any(x is None for x in (a,b,c)):
        return None
    a,b,c = set(a),set(b),set(c)
    assert len(a)==len(b)==len(c)==7
    returning = sorted((a & c)-b)
    return {'changes_from_original':7-len(a&c), 'changes_from_previous':7-len(b&c),
            'original_returning_count':len(returning),'original_returning_players':returning,
            'retained_from_both':len(a&b&c),'new_to_original':len(c-a)}


def extend_rows(frame, points):
    frame = frame.sort_values(['game','quarter','point_id'],kind='stable').copy()
    # point_id has scores as text; use validated score ordinal for chronological order.
    pmap = {p['point_id']:p for p in points}
    frame['qgoals'] = frame.point_id.map(lambda x:pmap[x]['qgoals'])
    frame = frame.sort_values(['game','quarter','qgoals']).reset_index(drop=True)
    done, records = {}, []
    for r in frame.to_dict('records'):
        pid, k = r['point_id'], r['prior_breaks']
        p = pmap[pid]
        previous = done.get(r['previous_point_id'])
        prev = pmap.get(r['previous_point_id'])
        r['linked_no_timeout'] = bool(r['no_timeout_pair'] and pd.notna(k) and
                                        (k==0 or (previous and previous['linked_no_timeout'])))
        r['history_no_timeout'] = bool(pd.notna(k) and k>0 and previous and
            not previous['current_timeout'] and (k==1 or previous['history_no_timeout']))
        r['first_broken_point_id'] = (r['previous_point_id'] if k==1 else
            previous['first_broken_point_id'] if pd.notna(k) and k>1 and previous else None)
        r['sub_group_requested'] = change_group(r['o_substitutions'])
        r['hold'] = 1-int(r['break'])
        r['prior_own_possessions'] = prev[p['receiver']+'_possessions'] if prev else None
        r['prior_opponent_possessions'] = prev[p['puller']+'_possessions'] if prev else None
        r['joint_workload'] = ('Unknown' if pd.isna(r['prior_total_throws']) or pd.isna(r['prior_possessions']) else
            ('21+ throws' if r['prior_total_throws']>20 else '0-20 throws')+' / '+
            ('4+ possessions' if r['prior_possessions']>=4 else '1-2 possessions'))
        r['joint_heavy'] = None if r['joint_workload']=='Unknown' else int(r['prior_total_throws']>20 and r['prior_possessions']>=4)
        r['changes_from_original'] = r['changes_from_previous_opening'] = None
        r['original_returning_count'] = r['original_returning_any'] = None
        r['original_returning_players'] = []
        r['three_lineups_known'] = False
        r['sat_full_point_eligible'] = False
        if k==2 and previous and r['first_broken_point_id']:
            first = pmap[r['first_broken_point_id']]
            side = p['receiver']
            assert first['receiver']==prev['receiver']==side
            assert first['break']==prev['break']==1
            result = compare_three(first[side]['start_line'],prev[side]['start_line'],p[side]['start_line'])
            if result:
                r['three_lineups_known']=True
                r['changes_from_original']=result['changes_from_original']
                r['changes_from_previous_opening']=result['changes_from_previous']
                r['original_returning_count']=result['original_returning_count']
                r['original_returning_any']=int(result['original_returning_count']>0)
                r['original_returning_players']=result['original_returning_players']
                r['sat_full_point_eligible']=not any(q['timeout'] or q['between_timeout'] or q['injury'] for q in (first,prev))
        r['original_change_group']=change_group(r['changes_from_original'])
        r['previous_opening_change_group']=change_group(r['changes_from_previous_opening'])
        done[pid]=r
        records.append(r)
    out=pd.DataFrame(records)
    assert out.point_id.is_unique
    assert out[out.linked_no_timeout].no_timeout_pair.all()
    for year,z in out[out.linked_no_timeout].groupby('season'):
        for k in range(1,4):
            assert len(z[z.prior_breaks==k])<=z[z.prior_breaks==k-1]['break'].sum(),(year,k)
    return out


def reconcile_rolling(frame):
    m=frame.set_index('point_id',drop=False)
    nxt={r['previous_point_id']:r for r in frame.to_dict('records') if pd.notna(r['previous_point_id'])}
    main=frame[frame.no_timeout_pair & frame.prior_breaks.notna()]
    rows, detail=[],[]
    for year,season in main.groupby('season'):
        for k in range(3):
            successes=season[(season.prior_breaks==k)&(season['break']==1)]
            opportunities=season[season.prior_breaks==k+1]
            old=set(successes.point_id); parents=set(opportunities.previous_point_id)
            lost,added=old-parents,parents-old
            reasons=Counter()
            for pid in sorted(lost):
                q=nxt.get(pid)
                reason='no_adjacent_scored_comparison' if q is None else 'next_point_timeout' if not q['no_timeout_pair'] else 'other'
                reasons[reason]+=1
                detail.append({'season':int(year),'stage_from':k,'kind':'removed','point_id':pid,
                               'next_point_id':q['point_id'] if q else None,'reason':reason})
            for pid in sorted(added):
                q=m.loc[pid]
                assert bool(q.previous_timeout) and not bool(q.current_timeout) and not bool(q.no_timeout_pair)
                detail.append({'season':int(year),'stage_from':k,'kind':'added','point_id':pid,
                               'next_point_id':nxt[pid]['point_id'],'reason':'timeout_two_points_before_next_stage'})
            assert len(old)-len(lost)+len(added)==len(opportunities)
            rows.append({'season':int(year),'stage_from':k,'preceding_breaks':len(old),'linked_survivors':len(old&parents),
                         'removed':len(lost),'removed_reasons':dict(reasons),'added':len(added),
                         'next_opportunities':len(opportunities)})
    return rows,detail


def main():
    points,audits,locations=load_inputs(include_historical=True)
    pairs,_=build_pairs(points)
    frame=extend_rows(make_rows(points,pairs,locations),points)
    reconciliation,detail=reconcile_rolling(frame)
    coverage=[]
    for year,a in sorted(audits.items()):
        z=frame[frame.season==int(year)]
        coverage.append({'season':int(year),'scheduled_final_regular_games':a['scheduled_final_games'],
                         'available_logs':len(a['verified_raw_hashes']),'missing_logs':len(a['missing_logs']),
                         'score_mismatch_games':len(a['score_mismatches']), 'audited_games':int(z.game.nunique()),
                         'scored_points':len(z),'known_stage_points':int(z.prior_breaks.notna().sum()),
                         'excluded_point_contexts':len(a['excluded_points']),
                         'period_end_censored':sum(p['outcome']=='period_end' and p['game'].startswith(year) for p in points),
                         'linked_points':int(z.linked_no_timeout.sum())})
    target=HERE/'artifacts/followup_decision_points.csv'
    frame.to_csv(target,index=False)
    dump(HERE/'artifacts/followup_points.json',points)
    dump(HERE/'artifacts/followup_reconciliation_detail.json',detail)
    dump(HERE/'followup_audit.json',{'date':'2026-12-07','coverage':coverage,'source_audits':audits,
                                  'rolling_reconciliation':reconciliation,'script_sha256':sha(__file__),
                                  'protocol_sha256':sha(HERE/'followup_protocol.json'),'decision_rows_sha256':sha(target)})
    print(json.dumps({'coverage':coverage,'rolling_2026':[r for r in reconciliation if r['season']==2026]},indent=2))


if __name__=='__main__':
    main()

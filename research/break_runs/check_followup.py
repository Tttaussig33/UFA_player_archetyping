"""Independent raw-event reconciliation of the multi-season extension."""
import json
import pandas as pd
from analyze import HERE, RAW, sha, dump


def main():
    rows=pd.read_csv(HERE/'artifacts/followup_decision_points.csv')
    points={p['point_id']:p for p in json.loads((HERE/'artifacts/followup_points.json').read_text())}
    counts={'known_stages':0,'lineups':0,'throws':0,'possessions':0,'three_lineups':0}
    assert rows.point_id.is_unique
    for game,z in rows.groupby('game'):
        root=RAW if game.startswith('2026') else HERE/'artifacts/historical_raw'
        raw=json.loads((root/f'{game}.json').read_text())['data']; stages={}
        for side in ['home','away']:
            quarter,sh,sa,streak,start=1,0,0,0,None
            for event in raw[side+'Events']:
                typ=event['type']
                if typ in [1,2]:start=typ
                if typ in [12,19,15,23]:
                    pid=f'{game}|Q{quarter}|{sh}-{sa}'
                    stages[pid,side]=streak
                    own=typ in [12,19]
                    br=(start==1 and own) or (start==2 and not own)
                    streak=streak+1 if br else 0
                    winner_home=(side=='home')==own
                    sh+=winner_home;sa+=not winner_home;start=None
                elif typ in [28,29,30,31,32,33]:
                    quarter=typ-26;streak=0;start=None
        for r in z.to_dict('records'):
            p=points[r['point_id']]
            if pd.notna(r['prior_breaks']):
                assert all(r['prior_breaks']==stages[r['point_id'],s] for s in ['home','away']),r['point_id']
                counts['known_stages']+=1
            if pd.isna(r['previous_point_id']):continue
            prev=points[r['previous_point_id']]
            assert prev['quarter']==p['quarter'] and prev['qgoals']+1==p['qgoals']
            for side,name in [(p['receiver'],'own'),(p['puller'],'opponent')]:
                a=prev[side];ev=raw[side+'Events'][a['start_idx']:a['end_idx']+1]
                assert r[f'prior_{name}_throws']==sum(e['type'] in [18,19,20,22,23] for e in ev)
            counts['throws']+=1
            assert r['prior_possessions']==r['prior_turnovers']+1
            assert r['prior_own_possessions']+r['prior_opponent_possessions']==r['prior_possessions']
            if r['prior_breaks']>0:assert r['prior_possessions']%2==0
            counts['possessions']+=1
            if pd.notna(r['o_substitutions']):
                s=p['receiver'];stream=raw[s+'Events']
                segment=stream[prev[s]['start_idx']:prev[s]['end_idx']+1]
                closing=next(e['line'] for e in reversed(segment) if e['type'] in [1,2,3,5,25])
                opening=stream[p[s]['start_idx']]['line']
                assert r['o_substitutions']==len(set(opening)-set(closing))
                counts['lineups']+=1
            if r['three_lineups_known']:
                first=points[r['first_broken_point_id']];s=p['receiver'];stream=raw[s+'Events']
                a,b,c=[set(stream[q[s]['start_idx']]['line']) for q in [first,prev,p]]
                assert r['changes_from_original']==len(c-a)
                assert r['changes_from_previous_opening']==len(c-b)
                assert r['original_returning_count']==len((a&c)-b)
                counts['three_lineups']+=1
    old=pd.read_csv(HERE/'artifacts/research_decision_points.csv').sort_values('point_id').reset_index(drop=True)
    current=rows[rows.season==2026].sort_values('point_id').reset_index(drop=True)
    assert set(old.columns)-set(current.columns)=={'opponent_other_game_break_rate','team_other_game_broken_rate'}
    shared_columns=list(old.columns.intersection(current.columns))
    for col in shared_columns:
        pd.testing.assert_series_equal(old[col],current[col],check_dtype=False,check_names=False)
    byid=rows.set_index('point_id')
    for r in rows[rows.linked_no_timeout & (rows.prior_breaks>0)].to_dict('records'):
        p=byid.loc[r['previous_point_id']]
        assert p.linked_no_timeout and p['break']==1 and p.prior_breaks+1==r['prior_breaks']
    result=json.loads((HERE/'followup_results.json').read_text())
    assert result['protocol_sha256']==sha(HERE/'followup_protocol.json')
    assert result['decision_rows_sha256']==sha(HERE/'artifacts/followup_decision_points.csv')
    assert result['script_sha256']==sha(HERE/'followup_stats.py')
    report={'date':'2026-12-07','games':int(rows.game.nunique()),'scored_points':len(rows),
            'raw_checks':counts,'original_2026_shared_columns_identical':shared_columns,
            'linked_parent_checks':True,'result_sha256':sha(HERE/'followup_results.json'),
            'script_sha256':sha(__file__),'limitations':['No video check of raw lineup coding.',
            'No wind or venue join; no Miller-Sanjurjo momentum estimate.']}
    dump(HERE/'followup_verification.json',report);print(json.dumps(report,indent=2))


if __name__=='__main__':main()

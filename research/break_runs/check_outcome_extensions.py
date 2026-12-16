"""Independent checks for the additional break-run estimates. Run after outcome_extensions.py."""
import json
from itertools import combinations
import numpy as np
import pandas as pd
from scipy import stats
from depth_inputs import HERE,read_sources,lineup_data


def separate_ols(x,y,cluster):
    # SVD of the raw, possibly redundant design, clustered using summed case influences.
    x=np.asarray(x,float)
    y=np.asarray(y,float)
    rank=np.linalg.matrix_rank(x)
    inverse=np.linalg.pinv(x,rcond=1e-11)
    beta=inverse@y
    e=y-x@beta
    score=pd.DataFrame(inverse.T*e[:,None]).groupby(np.asarray(cluster)).sum().to_numpy()
    n,g=len(x),len(score)
    return beta,(score.T@score)*(n-1)/(n-rank)*g/(g-1)


def check():
    out=json.loads((HERE/'outcome_extensions.json').read_text())
    f,perf,people,meta=read_sources()
    known,broad,validation=lineup_data(f,perf,people)
    assert out['sources']['sha256']==meta['sha256']
    z=known.loc[known.prior_breaks==1].copy().reset_index(drop=True)
    assert z.point_id.is_unique and len(z)==1977 and z.game.nunique()==460
    # Independently rebuild 365-day depth profiles for a spread of actual study dates,
    # using a new aggregation of the entire history on each date.
    inputs=pd.DataFrame([(g,t,p,*vals) for (g,t),team in perf.items() for p,vals in team.items()],
                        columns=['g','t','p','n','aec','holds'])
    inputs['day']=pd.to_datetime(inputs.g.str[:10])
    checks=0
    for (_,season) in z.groupby('season'):
        dates=sorted(season.game.str[:10].unique())
        for day in (dates[0],dates[len(dates)//2],dates[-1]):
            date=pd.Timestamp(day)
            prev=inputs.loc[(inputs.day<date)&(inputs.day>=date-pd.Timedelta(days=365))]
            player=prev.groupby('p')[['n','aec','holds']].sum()
            elig=player[player.n>=10]
            for row in season.loc[season.game.str[:10]==day].itertuples():
                team=row.receiving_team
                roster_game=max(g for g,t in people if g[:4]==day[:4] and t==team and g[:10]<day)
                roster=people[roster_game,team]
                pool=elig.loc[elig.index.isin(roster)]
                good=pool.aec/pool.n>prev.aec.sum()/prev.n.sum()
                strong=pool.holds/pool.n>prev.holds.sum()/prev.n.sum()
                assert (len(pool),int(good.sum()),int((good&strong).sum()))==(row.rated,row.good,row.both)
                assert len(set(pool[good].index)-set(row.prior7))==row.reserve_good
                checks+=1
    # Alternative parameterization with eight substitution intercepts and no grand intercept.
    fixed=pd.get_dummies(z[['receiving_team','pulling_team','quarter','season']].astype(str),dtype=float,drop_first=True)
    n=pd.DataFrame({'home':z.home,'score':z.score_margin_receiving,'clock':z.elapsed/60,
                    'duration':z.prior_point_seconds/60,'throws':np.log(1+z.prior_total_throws),
                    'poss':np.log(1+z.prior_possessions),'width':z.rotation,'skill':z.good,'assessed':z.rated,
                    'historyO':z.form_o,'historyD':z.form_d,'w1':z.along_field_mph,
                    'w2':z.across_field_mph,'indoors':z.weather_status.eq('indoor').astype(float)})
    dummy=pd.get_dummies(z.o_substitutions,dtype=float)
    x=pd.concat([dummy,n,fixed],axis=1).to_numpy()
    beta,cov=separate_ols(x,z.hold,z.game)
    result=out['single']['good']['regression']
    for count,row in enumerate(result['rates']):
        sample=z[z.o_substitutions.eq(count)]
        assert (len(sample),sum(sample.hold))==(row['n'],row['holds'])
        assert np.isclose(100*(beta[count]+x[:,8:].mean(axis=0)@beta[8:]),row['standardized_pct'])
        assert int((sample.turn==0).sum())==out['depth_summary']['regression_subset'][str(count)]['no_turnover']
    tests=[]
    for i,j in combinations(range(8),2):
        effect=beta[j]-beta[i]
        se=(cov[j,j]+cov[i,i]-2*cov[i,j])**.5
        row=next(row for row in result['all_pairs'] if row['term']==f'{j} vs {i}')
        assert np.allclose([effect*100,se*100],[row['estimate'],row['se']])
        tests.append((2*stats.t.cdf(-abs(effect/se),459),row['p_holm']))
    high=0
    for j,(p,adjusted) in enumerate(sorted(tests)):
        high=max(high,min(1,p*(28-j)))
        assert np.isclose(high,adjusted)
    # One joint fully interacted trend design with calendar time centered on 2024.
    t=f.loc[f.linked_no_timeout & (f.season>=2023) & f.prior_breaks.isin([0,1])]
    terms=pd.get_dummies(t[['receiving_team','pulling_team','quarter']].astype(str),drop_first=True,dtype=float)
    a=np.column_stack([np.ones(len(t)),t.season-2024,t.elapsed/60,t.score_margin_receiving,terms])
    b=a*t.prior_breaks.to_numpy()[:,None]
    coef,cv=separate_ols(np.column_stack([a,b]),t['break'],t.game)
    j=a.shape[1]+1
    assert np.isclose(coef[j]*100,out['year']['adjusted']['joint_gap']['estimate'])
    assert np.isclose(np.sqrt(cv[j,j])*100,out['year']['adjusted']['joint_gap']['se'])
    print('Verified',checks,'prior depth records, 8 rates, 28 pairwise contrasts, Holm p-values and direct slope difference.')


if __name__=='__main__':
    check()

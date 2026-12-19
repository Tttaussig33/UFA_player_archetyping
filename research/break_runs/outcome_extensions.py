"""Year trends, field position, substitution counts and skill depth.
Reproduce from project root: .venv/bin/python research/break_runs/outcome_extensions.py
Exploratory analyses of preserved data. Writes a summary only to this study directory.
"""
from itertools import combinations
import json
import numpy as np
import pandas as pd
from scipy import stats
from depth_inputs import HERE, read_sources, lineup_data, digest
from followup_stats import add_holm, wald
from presentation_regressions import fit, indicators, GROUPS


def contrast(model, weights, term, scale=100):
    beta,cov,diag,names=model
    v=np.zeros(len(names))
    for name,weight in weights.items():
        v[names.index(name)] += weight
    diff=float(v@beta)
    se=float(np.sqrt(v@cov@v))
    critical=stats.t.ppf(.975,diag['df'])
    return dict(term=term,estimate=scale*diff,ci95=[scale*(diff-critical*se),scale*(diff+critical*se)],
                se=scale*se,p_value=float(2*stats.t.sf(abs(diff/se),diag['df'])))


def stage_models(f,first_year=2023,adjusted=True,outcome='break',include_timeout=False,
                 start_position=False,until=2026):
    z=f[f.prior_breaks.isin([0,1]) & f.season.between(first_year,until)].copy()
    if not include_timeout:
        z=z[z.linked_no_timeout]
    if outcome=='conversion':
        z=z[z.turn.eq(1)]
        outcome='break'
    if start_position or outcome=='first_y':
        z=z[z.first_y.notna()]
    # Fully interact the controls with stage to allow distinct intercepts and slopes.
    # Cluster the stacked model by game, retaining covariance across stage estimates.
    # Fit each stage separately for its original residual degrees-of-freedom adjustment.
    parts=[]; data={}; n=0;scale=1 if outcome=='first_y' else 100
    for k in (0,1):
        d=z.loc[z.prior_breaks.eq(k)].copy()
        num={'year':d.season-first_year}
        fixed=[]
        if adjusted:
            num.update(score=d.score_margin_receiving,minutes=(720-d.elapsed)/60)
            fixed=['receiving_team','pulling_team','quarter']
        if start_position:
            num['position']=d.first_y
            for q in (10,20,30,40):
                num['hinge'+str(q)]=(d.first_y-q).clip(lower=0)
        cols=pd.DataFrame({'intercept':1.,**num},index=d.index)
        if fixed:
            mat=fit(d,outcome,num,fixed)
            cols=pd.concat([cols,indicators(d,fixed)],axis=1)[mat[3]]
        else:
            from followup_stats import fit_cluster_ols
            mat=(*fit_cluster_ols(cols,d[outcome],d.game),list(cols.columns))
        out=contrast(mat,{'year':1.},'first' if k==0 else 'second',scale)
        out.update(n=len(d),games=d.game.nunique())
        parts.append(out)
        for name,v in cols.items():
            if name!='intercept' or k!=0:
                data[str(k)+name]=v.reindex(z.index,fill_value=0.)
        n+=len(d)
    from followup_stats import fit_cluster_ols
    design=pd.DataFrame({'intercept':1.,**data},index=z.index)
    stacked=(*fit_cluster_ols(design,z[outcome],z.game),list(design.columns))
    assert stacked[2]['rank']==len(stacked[3]) and len(z)==n
    gap=contrast(stacked,{'1year':1.,'0year':-1.},'second_minus_first',scale)
    assert abs(gap['estimate']-(parts[1]['estimate']-parts[0]['estimate']))<1e-6
    gap.update(n=len(z),games=z.game.nunique())
    add_holm(parts)
    combined=add_holm([r.copy() for r in (parts+[gap])])
    return {'separate':parts,'joint_gap':gap,'holm_sensitivity_all_three':[r['p_holm'] for r in combined]}


def yearly(f):
    a=f.loc[f.linked_no_timeout & f.prior_breaks.isin([0,1])]
    counts=[]
    for (k,yr),d in a.groupby(['prior_breaks','season']):
        counts.append(dict(stage=int(k),year=int(yr),points=len(d),breaks=int(d['break'].sum()),
                           turnovers=int(d.turn.sum()),throw_y_mean=float(d.first_y.mean()),
                           located=int(d.first_y.count()),own_end=int((d.first_y<20).sum())))
    out={'by_year':counts,'unadjusted':stage_models(f,adjusted=False),'adjusted':stage_models(f),
         'including_timeouts':stage_models(f,include_timeout=True),
         'turnover':stage_models(f,outcome='turn'),'conversion':stage_models(f,outcome='conversion'),
         'change_2022_23':stage_models(f,2022,until=2023),
         'same_located_2022_23':stage_models(f[f.first_y.notna()],2022,until=2023),
         'location_change':stage_models(f,2022,until=2023,outcome='first_y'),
         'change_given_position':stage_models(f,2022,until=2023,start_position=True)}
    prior=json.loads((HERE/'presentation_regressions.json').read_text())
    for name,tag in [('adjusted','year_primary'),('unadjusted','year_unadjusted')]:
        for old,r in zip(prior[tag],out[name]['separate']):
            assert np.isclose(r['estimate'],old['risk_difference_pp']) and np.isclose(r['p_holm'],old['p_holm'])
    return out


def lineup_design(z,skill='good',weather=True,grouped=False,*,duration=True):
    keys=GROUPS if grouped else list(map(str,range(8)))
    category=z.sub_group_requested if grouped else z.o_substitutions.astype(int).astype(str)
    num={'sub'+g:category.eq(g).astype(float) for g in keys[1:]}
    if z.prior_breaks.nunique()>1:
        num['two']=z.prior_breaks.eq(2).astype(float)
    num.update(home=z.home,score=z.score_margin_receiving,minutes=(720-z.elapsed)/60,
               **({'duration': z.prior_point_seconds / 60} if duration else {}),
               throws=np.log1p(z.prior_total_throws),
               possessions=np.log1p(z.prior_possessions),prior_o=z.form_o,prior_d=z.form_d,
               rotation=z.rotation)
    if weather:
        num.update(along=z.along_field_mph,across=z.across_field_mph,
                   indoor=z.weather_status.eq('indoor').astype(float))
    if skill:
        exposure='reserve_rated' if skill.startswith('reserve_') else ('rated20' if skill.endswith('20') else 'rated')
        num.update(eligible=z[exposure].astype(float),skilled=z[skill].astype(float))
        if skill.startswith('reserve_'):
            num.update(on_line_good=z.good-z.reserve_good,on_line_rated=z.rated-z.reserve_rated)
    return keys,category,num,['season','quarter','receiving_team','pulling_team']


def evaluate(model,z,keys,cat):
    b,c,diag,names=model
    offsets={k:0. if k=='0' else float(b[names.index('sub'+k)]) for k in keys}
    ref=z.hold.mean()-cat.map(offsets).mean()
    counts=[]
    for k in keys:
        d=z.loc[cat.eq(k)]
        counts.append(dict(changes=k,n=len(d),games=d.game.nunique(),holds=int(d.hold.sum()),
                           observed_pct=100*float(d.hold.mean()),standardized_pct=100*float(ref+offsets[k])))
    pairs=[]
    for a,h in combinations(keys,2):
        weights={'sub'+h:1.}
        if a!='0':
            weights['sub'+a]=-1.
        pairs.append(contrast(model,weights,h+' vs '+a))
    base=add_holm([r.copy() for r in pairs if r['term'].endswith('vs 0')])
    res=dict(n=len(z),games=z.game.nunique(),df=diag['df'],rates=counts,versus_zero=base,
             all_pairs=add_holm(pairs),omnibus=wald(b,c,[names.index('sub'+v) for v in keys[1:]],diag['df']),
             outside=[diag['prediction_below_zero'],diag['prediction_above_one']])
    if 'skilled' in names:
        res['per_extra_skilled_player']=contrast(model,{'skilled':1.},'per extra skilled player')
    return res


def lineup(z,skill='good',weather=True,grouped=False,*,duration=True):
    keys,cat,num,fx=lineup_design(z,skill,weather,grouped,duration=duration)
    model=fit(z,'hold',num,fx)
    return evaluate(model,z,keys,cat)


def modifiers(z,field='skilled',skill='good',grouped=True):
    keys,cat,num,fx=lineup_design(z,skill,True,grouped)
    x=num[field]
    names=['by'+k for k in keys[1:]]
    for k in keys[1:]:
        num['by'+k]=num['sub'+k]*(x-x.mean())
    mod=fit(z,'hold',num,fx)
    w=wald(mod[0],mod[1],[mod[3].index(n) for n in names],mod[2]['df'])
    return {'n':len(z),'games':z.game.nunique(),'mean':float(x.mean()),'joint':w,
            'full_vs_none_slope':contrast(mod,{'by7':1.},'interaction: seven versus zero'),
            'full_vs_none_at_quartiles':[contrast(mod,{'by7':q-x.mean(),'sub7':1.},str(q))
                                          for q in [x.quantile(.25),x.quantile(.75)]]}


def sensitivity(z, *, duration=True):
    from scipy.special import expit
    from scipy.optimize import minimize
    keys,cat,num,fx=lineup_design(z,duration=duration)
    basic=fit(z,'hold',num,fx)
    x=pd.concat([pd.DataFrame({'intercept':1.,**num},index=z.index),indicators(z,fx)],axis=1)[basic[3]]
    # Marginal probabilities from a logistic model on the identical points.
    # Check the gradient to detect numerical non-convergence.
    m=x.to_numpy(float)
    m/=np.maximum(np.std(m,axis=0),1.0)
    y=z.hold.to_numpy()
    def objective(coef):
        eta=m@coef
        return np.logaddexp(0,eta).sum()-eta@y, m.T@(expit(eta)-y)
    fitted=minimize(objective,np.zeros(m.shape[1]),jac=True,method='BFGS',options={'gtol':1e-6,'maxiter':1000})
    assert max(abs(fitted.jac))<1e-4
    base=m@fitted.x-m[:,1:8]@fitted.x[1:8]
    logistic=[float(100*expit(base+offset).mean()) for offset in [0,*fitted.x[1:8]]]
    # Decompose holds into disjoint point outcomes using exactly the same design.
    z=z.assign(clean=1-z.turn,recovery=z.turn*z.hold)
    parts={o:fit(z,o,num,fx) for o in ('clean','recovery')}
    assert np.allclose(parts['clean'][0]+parts['recovery'][0],basic[0])
    contrasts={f'{i} vs 7':{out:contrast(mod,{'sub'+i:1,'sub7':-1},out) for out,mod in parts.items()}
               for i in ('3','5')}
    # Model nonlinear duration and time, clock extremes, same team in each separate season.
    var=dict(num)
    if duration:
        for q in (.5,1,2):
            var['d'+str(q)]=(var['duration']-q).clip(lower=0)
    var['final_minute']=z.elapsed.ge(660).astype(float)
    var['clock_final']=(1-var['minutes']).clip(lower=0)
    var['prior_margin_abs']=abs(var['score'])
    flexible=evaluate(fit(z,'hold',var,fx),z,keys,cat)
    a=z.assign(receiver_season=z.receiving_team+'_'+z.season.astype(str),
               puller_season=z.pulling_team+'_'+z.season.astype(str))
    ts=evaluate(fit(a,'hold',num,['receiver_season','puller_season','quarter']),z,keys,cat)
    support={}
    for i,j in [(3,7),(5,7),(5,3),(7,0)]:
        zz=z[z.o_substitutions.isin([i,j])].copy()
        valid=zz.groupby(['receiving_team','game']).o_substitutions.transform('nunique')==2
        pairs=zz.loc[valid]
        means=pairs.groupby(['receiving_team','game','o_substitutions']).hold.mean().unstack()
        paired=means[i]-means[j]
        support[f'{i} vs {j}']={'teams':int(pairs.receiving_team.nunique()),
            'team_games':pairs.groupby(['receiving_team','game']).ngroups,'points':len(pairs),'mean_paired_pp':float(100*paired.mean())}
    folds={}
    for yr in sorted(z.season.unique()):
        res=lineup(z.loc[z.season!=yr],duration=duration)
        folds[str(yr)]={'rates':[r['standardized_pct'] for r in res['rates']],
                        'top':max(res['rates'],key=lambda r:r['standardized_pct'])['changes']}
    return dict(logistic_rates=logistic,logistic_grad=float(max(abs(fitted.jac))),
                logistic_max_coef=float(max(abs(fitted.x))),hold_components=contrasts,
                flexible=flexible,team_by_season=ts,within_team_same_game=support,leave_one_season_out=folds)


def describe_depth(z):
    tg=z.drop_duplicates(['game','receiving_team'])
    return {'team_game_n':len(tg),'prior_games_checked':bool((tg.prev_game.str[:10]<tg.game.str[:10]).all()),
            'team_game_quartiles':{f:tg[f].quantile([.25,.5,.75]).tolist()
                                   for f in ['rated','good','both','pool_size']},
            'point_means':{f:float(z[f].mean()) for f in ['good','both','rated','reserve_good']},
            'regression_subset':{int(k):dict(teams=d.receiving_team.nunique(),seconds=d.prior_point_seconds.median(),
                  turnovers=int(d.turn.sum()),recoveries=int((d.turn*d.hold).sum()),
                  no_turnover=len(d)-int(d.turn.sum())) for k,d in z.groupby('o_substitutions')}}


def analyze(f,known,broad,validation,meta):
    z=known.loc[known.prior_breaks.eq(1)].copy()
    no_weather=broad.loc[broad.prior_breaks.eq(1)]
    previous=lineup(known,skill=None,grouped=True)
    old=json.loads((HERE/'presentation_regressions.json').read_text())['lineup_primary']
    for a,b in zip(previous['versus_zero'],old['against_no_changes']):
        assert abs(a['estimate']-b['risk_difference_pp'])<1e-5
        assert abs(a['p_holm']-b['p_holm'])<1e-6
    depth_checks={}
    for skill in ['good','both','holds','good20','reserve_good']:
        depth_checks[skill]={'regression':lineup(z,skill=skill),
                             'modifier':modifiers(z,skill=skill,grouped=False)}
    result={'method':{
        'status':'Exploratory extension to the dated event research, following examination of trends and grouped substitutions.',
        'stage':'Linked, no timeout. Stages 0 and 1. Trend per year 2023–26. Separate 2022–23 comparisons of the rule transition. Linear spline with slope changes in opening throwing Y at 10/20/30/40 yards in position-adjusted model.',
        'outcomes':'Percentages and percentage point differences. Location in yards from the receiving back line. CIs pointwise. Game-clustered CR1 covariance, two-sided t or joint F. Stage/year slope comparisons interact every control with stage.',
        'multiplicity':'Two season slopes (Holm) in each specification. Direct interaction tested separately, also report all-three sensitivity. Exact counts use all 28 pairs per model, grouped models retain original three vs zero. Additional models are sensitivity analyses, not independent replication.',
        'sample':'Separate sample for hold following exactly one break. Retain current timeouts. Same weather-matched adjustment and team and season controls as presentation_regressions.py, with skilled and rateable counts. Fully adjusted standardized values average predictions setting the substitution indicator over this same covariate distribution.',
        'skill':'Players starting any scored regulation point in the team’s preceding audited game of the season. At least 10 graded receiving starts in prior 365 days, current date excluded, using available audited games since 2021. Above previous pooled league mean aEC per starter on the first possession. Completed throws credit thrower and receiver, drops only receiver and other turnovers only thrower. Starting seven unchanged through this possession. AEC supplied retrospectively, not a prospective model refit.',
        'variants':'good = above mean aEC, both = also above pooled prior hold rate, holds = prior hold rate alone, good20 = 20 starts, reserve_good = prior group outside the seven who finished the break with departing skill and eligible counts controlled. Gradeability exclusions overlap.',
        'validation':'For each player-start whose pregame history qualifies, compare future aEC and holds. Keys (above aEC, above hold); values [player starts, aEC sum, holds]. Counts shared by teammates. Team-game availability check uses subsequent game only for validation.',
        'caution':'The earlier roster estimates potential contributors. It does not confirm game-day availability or identify a causal substitution policy.'},
        'sources':meta,'year':yearly(f),'depth_check':validation,'depth_summary':describe_depth(z),
        'original_pooled':previous,'pooled_with_skill':lineup(known,grouped=True),'pooled_exact':lineup(known),
        'single':depth_checks,'same_no_weather':lineup(z,weather=False),
        'one_no_weather':lineup(no_weather,weather=False),'post_rule':lineup(z[z.season>=2023]),
        'one_unchanged_controls':lineup(z,skill=None),'sensitivity':sensitivity(z),
        'interactions':{k:modifiers(z,k,grouped=False) for k in ['duration','minutes','rotation']}}
    return result


if __name__=='__main__':
    f,perf,people,meta=read_sources()
    k,b,v=lineup_data(f,perf,people)
    out=analyze(f,k,b,v,meta)
    out['scripts']={name:digest(HERE/name) for name in ('outcome_extensions.py','depth_inputs.py','presentation_regressions.py','followup_stats.py')}
    (HERE/'outcome_extensions.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    print('Reconciled original grouped estimates. Analyzed',len(f),'points,',len(k),'full decisions,',out['single']['good']['regression']['n'],'after one break.')

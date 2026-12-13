"""Cluster-aware inference and descriptive follow-up. No production writes."""
from __future__ import annotations
import json
import warnings
import numpy as np
import pandas as pd
from scipy import stats
from analyze import HERE, dump, sha

SEED=20261207
STAGES=[0,1,2,3]
SUBS=['0','1-3','4-6','7']


def holm(p):
    out=[None]*len(p)
    idx=sorted((i for i,v in enumerate(p) if v is not None and np.isfinite(v)),key=lambda i:p[i])
    high=0.
    for rank,i in enumerate(idx):
        high=max(high,(len(idx)-rank)*p[i]);out[i]=float(min(1,high))
    return out


def add_holm(rows,key='p_value',outkey='p_holm'):
    for r,p in zip(rows,holm([r.get(key) for r in rows])):
        r[outkey]=p
        r['significant_05_holm']=p is not None and p<.05
    return rows


def cluster_rates(frame,key='prior_breaks',levels=STAGES,draws=10000,value='break',seed=SEED):
    z=frame[frame[key].isin(levels)].copy()
    games=sorted(z.game.unique());gi={g:i for i,g in enumerate(games)};ki={k:i for i,k in enumerate(levels)}
    arr=np.zeros((len(games),len(levels),2))
    for (g,k),d in z.groupby(['game',key]):
        arr[gi[g],ki[k]]=[d[value].sum(),len(d)]
    totals=arr.sum(axis=0)
    rate=np.divide(totals[:,0],totals[:,1],out=np.full(len(levels),np.nan),where=totals[:,1]>0)
    score=np.divide(arr[:,:,0]-arr[:,:,1]*rate,totals[:,1],out=np.zeros(arr.shape[:2]),where=totals[:,1]>0)
    G=len(games)
    cov=(score.T@score)*G/(G-1) if G>1 else np.full((len(levels),len(levels)),np.nan)
    rng=np.random.default_rng(seed);samples=[]
    for start in range(0,draws,100):
        a=arr[rng.integers(0,G,(min(100,draws-start),G))].sum(axis=1)
        samples.append(np.divide(a[:,:,0],a[:,:,1],out=np.full(a.shape[:2],np.nan),where=a[:,:,1]>0))
    boot=np.concatenate(samples) if draws else np.empty((0,len(levels)))
    rows=[]
    for i,k in enumerate(levels):
        b=boot[:,i];b=b[np.isfinite(b)]
        rows.append({key:int(k) if isinstance(k,(int,np.integer)) else k,'n':int(totals[i,1]),
                     'successes':int(totals[i,0]),'rate':float(rate[i]),'games':int((arr[:,i,1]>0).sum()),
                     'se':float(np.sqrt(cov[i,i])),'ci95':np.quantile(b,[.025,.975]).tolist() if len(b) else None,
                     'valid_bootstrap_draws':len(b)})
    return {'rows':rows,'rate':rate,'cov':cov,'boot':boot,'G':G,'levels':levels}


def rate_contrast(result,a,b):
    ia,ib=result['levels'].index(a),result['levels'].index(b)
    v=np.zeros(len(result['levels']));v[ia]=1;v[ib]=-1
    diff=float(v@result['rate']);se=float(np.sqrt(max(0,v@result['cov']@v)))
    boot=result['boot'][:,ia]-result['boot'][:,ib];boot=boot[np.isfinite(boot)]
    return {'higher_stage':a,'reference_stage':b,'difference_pp':100*diff,'se_pp':100*se,
            'ci95_pp':(100*np.quantile(boot,[.025,.975])).tolist(),
            'p_value':float(2*stats.t.sf(abs(diff/se),result['G']-1)) if se>0 else None,
            'cluster_games':result['G'],'degrees_freedom':result['G']-1}


def summaries(frame,keys,change_field='o_substitutions'):
    rows=[]
    for group,d in frame.groupby(keys,dropna=False,sort=True):
        if not isinstance(group,tuple):group=(group,)
        keys_out={k:None if pd.isna(v) else int(v) if isinstance(v,(np.integer,int)) else v for k,v in zip(keys,group)}
        known=d[change_field].dropna()
        rows.append({**keys_out,'n':len(d),'games':int(d.game.nunique()),'holds':int(d.hold.sum()),
                     'hold_rate':float(d.hold.mean()),'breaks':int(d['break'].sum()),'broken_rate':float(d['break'].mean()),
                     'known_lineups':len(known),'change_field':change_field,'mean_players_changed':float(known.mean()) if len(known) else None,
                     'full_change_n':int((known==7).sum()),'no_change_n':int((known==0).sum())})
    return rows


def fit_cluster_ols(X,y,groups):
    X=np.asarray(X,float);y=np.asarray(y,float);groups=np.asarray(groups)
    n,p=X.shape;rank=np.linalg.matrix_rank(X)
    beta=np.linalg.lstsq(X,y,rcond=None)[0]
    residual=y-X@beta
    _,idx=np.unique(groups,return_inverse=True);G=int(idx.max()+1)
    score=np.zeros((G,p));np.add.at(score,idx,X*residual[:,None])
    bread=np.linalg.pinv(X.T@X)
    covariance=bread@(score.T@score)@bread*G/(G-1)*(n-1)/(n-rank)
    return beta,covariance,{'n':n,'parameters':p,'rank':int(rank),'games':G,'df':G-1,
                           'normal_equation_error':float(np.max(np.abs(X.T@residual))),
                           'prediction_below_zero':int((X@beta<0).sum()),'prediction_above_one':int((X@beta>1).sum())}


def coefficient(beta,cov,diag,names,name):
    i=names.index(name);b=float(beta[i]);se=float(np.sqrt(max(0,cov[i,i])));critical=stats.t.ppf(.975,diag['df'])
    return {'term':name,'risk_difference_pp':100*b,'se_pp':100*se,
            'ci95_pp':[100*(b-critical*se),100*(b+critical*se)],
            'p_value':float(2*stats.t.sf(abs(b/se),diag['df'])) if se>0 else None}


def wald(beta,cov,indices,df):
    b=beta[indices];c=cov[np.ix_(indices,indices)];rank=np.linalg.matrix_rank(c)
    if rank<len(indices):return {'p_value':None,'reason':'singular contrast covariance','rank':int(rank)}
    f=float(b@np.linalg.pinv(c)@b/len(indices))
    return {'F':f,'df_num':len(indices),'df_denom':df,'p_value':float(stats.f.sf(f,len(indices),df))}


def outcome_model(frame,returning=False,interaction=False):
    required=['prior_total_throws','prior_possessions','elapsed','score_margin_receiving','o_substitutions']
    if returning:required+=['original_returning_any']
    z=frame.dropna(subset=required).copy();X=pd.DataFrame({'intercept':np.ones(len(z))},index=z.index)
    for g in SUBS[1:]:X['changes_'+g]=(z.sub_group_requested==g).astype(float)
    if z.prior_breaks.nunique()>1:X['after_two_breaks']=(z.prior_breaks==2).astype(float)
    for name,col in [('log_throws',np.log1p(z.prior_total_throws)),('log_possessions',np.log1p(z.prior_possessions)),
                     ('score_margin',z.score_margin_receiving),('clock_minutes',z.elapsed/60)]:
        X[name]=col-col.mean()
    for name in ['receiving_team','pulling_team','season','quarter']:
        extra=pd.get_dummies(z[name].astype(str),prefix=name,drop_first=True,dtype=float)
        X=pd.concat([X,extra],axis=1)
    if returning:X['original_player_returned']=z.original_returning_any.astype(float)
    if interaction:
        X['joint_heavy']=z.joint_heavy.astype(float)
        for g in SUBS[1:]:X['heavy_x_changes_'+g]=X['changes_'+g]*X.joint_heavy
    if len(z)<2*X.shape[1]:return {'status':'insufficient_sample','n':len(z),'parameters':X.shape[1]}
    b,c,d=fit_cluster_ols(X,z.hold,z.game);names=list(X.columns)
    if d['rank']<len(names):return {'status':'rank_deficient','diagnostics':d,'columns':names}
    requested=['changes_'+g for g in SUBS[1:]]
    if returning:requested+=['original_player_returned']
    coeff=[coefficient(b,c,d,names,x) for x in requested]
    add_holm(coeff)
    joint=wald(b,c,[names.index('changes_'+g) for g in SUBS[1:]],d['df'])
    result={'status':'ok','diagnostics':d,'coefficients':coeff,'substitution_joint_test':joint,
            'reference':'0 changes','outcome':'next scored point is a hold',
            'group_counts':z.sub_group_requested.value_counts().to_dict(),
            'columns':names,'all_coefficients':dict(zip(names,b.tolist())),
            'scope':'linear probability model; game-clustered CR1 covariance, t(G-1) intervals; adjusted association only'}
    if interaction:
        terms=['heavy_x_changes_'+g for g in SUBS[1:]]
        result['workload_interactions']=add_holm([coefficient(b,c,d,names,x) for x in terms])
        result['workload_interaction_joint_test']=wald(b,c,[names.index(x) for x in terms],d['df'])
    return result


def workload_associations(z,draws=2000):
    out=[]
    for field in ['prior_total_throws','prior_possessions','prior_point_seconds']:
        x=z[['game',field,'o_substitutions']].dropna()
        groups=[v[[field,'o_substitutions']].to_numpy() for _,v in x.groupby('game')]
        rho=float(stats.spearmanr(x[field],x.o_substitutions).statistic)
        rng=np.random.default_rng(SEED);boot=[]
        for _ in range(draws):
            a=np.concatenate([groups[i] for i in rng.integers(0,len(groups),len(groups))])
            boot.append(stats.spearmanr(a[:,0],a[:,1]).statistic)
        boot=np.array(boot);boot=boot[np.isfinite(boot)]
        out.append({'workload':field,'n':len(x),'games':len(groups),'spearman_rho':rho,
                    'ci95':np.quantile(boot,[.025,.975]).tolist(),
                    'p_value':float((1+(np.abs(boot-rho)>=abs(rho)).sum())/(len(boot)+1)),
                    'bootstrap_draws':len(boot),'test':'two-sided centered whole-game bootstrap, exploratory'})
    return add_holm(out)


def year_tests(frame):
    years=sorted(int(x) for x in frame.season.unique());annual={};rows=[]
    for year in years:
        r=cluster_rates(frame[frame.season==year],seed=SEED+year);annual[year]=r
        rows.extend([{'season':year,**x} for x in r['rows']])
    changes=[]
    for y0,y1 in zip(years,years[1:]):
        for k in STAGES:
            a,b=annual[y1],annual[y0];diff=a['rate'][k]-b['rate'][k]
            va,vb=a['cov'][k,k],b['cov'][k,k];se=np.sqrt(va+vb)
            df=(va+vb)**2/(va**2/(a['G']-1)+vb**2/(b['G']-1))
            boot=a['boot'][:,k]-b['boot'][:,k];boot=boot[np.isfinite(boot)]
            changes.append({'from_year':y0,'to_year':y1,'prior_breaks':k,'difference_pp':float(100*diff),
                            'ci95_pp':(100*np.quantile(boot,[.025,.975])).tolist(),'degrees_freedom':float(df),
                            'p_value':float(2*stats.t.sf(abs(diff/se),df))})
    add_holm(changes)
    omnibus=[]
    for k in STAGES:
        rate=np.array([annual[y]['rate'][k] for y in years]);variance=np.array([annual[y]['cov'][k,k] for y in years])
        w=1/variance;mean=np.sum(w*rate)/w.sum();Q=float(np.sum(w*(rate-mean)**2))
        omnibus.append({'prior_breaks':k,'chi_square':Q,'df':len(years)-1,'p_value':float(stats.chi2.sf(Q,len(years)-1))})
    add_holm(omnibus)
    return {'rates':rows,'adjacent_year_contrasts':changes,'omnibus':omnibus}


def main():
    frame=pd.read_csv(HERE/'artifacts/followup_decision_points.csv')
    audit=json.loads((HERE/'followup_audit.json').read_text())
    result={'date':'2026-12-07','scope':audit['coverage'],'rolling_reconciliation':audit['rolling_reconciliation'],
            'protocol_sha256':sha(HERE/'followup_protocol.json'),'script_sha256':sha(__file__),
            'decision_rows_sha256':sha(HERE/'artifacts/followup_decision_points.csv'),'stage_2026':{}}
    result['inference_details']={
        'stage_intervals':'10000 whole-game percentile bootstrap draws; pointwise, not multiplicity-adjusted.',
        'year_tests':'Independent annual game-cluster ratio variances; adjacent contrasts use Welch-Satterthwaite degrees of freedom; omnibus inverse-variance Wald chi-square with 5 df.',
        'workload_tests':'2000 whole-game bootstrap draws; centered two-sided approximate bootstrap test; minimum attainable p=1/2001.',
        'return_model_holm':'Four coefficients (three substitution groups and any original player returning) in one Holm family.',
        'year_dependence':'Games treated as independent across seasons; recurring franchise dependence is not additionally clustered.'}
    current=frame[frame.season==2026]
    for label,z in [('linked',current[current.linked_no_timeout]),
                    ('rolling_original',current[current.no_timeout_pair & current.prior_breaks.notna()]),
                    ('inclusive',current[current.prior_breaks.notna()])]:
        r=cluster_rates(z)
        contrasts=add_holm([rate_contrast(r,k,k-1) for k in [1,2,3]])
        result['stage_2026'][label]={'rates':r['rows'],'adjacent_contrasts':contrasts}
    linked=frame[frame.linked_no_timeout & frame.prior_breaks.isin(STAGES)]
    result['year_comparison']=year_tests(linked)
    teams=set.intersection(*(set(z.receiving_team) for _,z in frame.groupby('season')))
    common=linked[linked.receiving_team.isin(teams)&linked.pulling_team.isin(teams)]
    result['common_teams']={'team_ids':sorted(teams),'n':len(common),'games':int(common.game.nunique()),
                            **year_tests(common)}
    post=frame[frame.no_timeout_pair & frame.prior_breaks.isin([1,2])]
    result['regrouped_lineups']=summaries(post,['season','prior_breaks','sub_group_requested'])
    two=post[post.prior_breaks==2]
    result['after_two_vs_original']=summaries(two,['season','original_change_group'],'changes_from_original')
    result['after_two_vs_previous']=summaries(two,['season','previous_opening_change_group'],'changes_from_previous_opening')
    result['returning_original_players']=summaries(two,['season','original_returning_count'])
    result['returning_strict']=summaries(two[two.sat_full_point_eligible],['season','original_returning_count'])
    result['returning_known_n_by_year']=two.groupby('season').agg(total=('point_id','size'),
        three_lineups_known=('three_lineups_known','sum'),sat_full_point_eligible=('sat_full_point_eligible','sum')).reset_index().to_dict('records')
    allpost=frame[frame.no_timeout_pair & (frame.prior_breaks>0)]
    result['workload_tables']={field:summaries(allpost,['season',field]) for field in
        ['prior_total_throws_band','prior_possessions_band','prior_point_seconds_band','joint_workload']}
    result['workload_by_stage']=summaries(post,['season','prior_breaks','joint_workload','sub_group_requested'])
    result['workload_associations_2026']=workload_associations(allpost[allpost.season==2026])
    result['role_proxy']=summaries(post,['season','prior_breaks','sub_group_requested','added_d_leaning_players'])
    outcomes=frame[frame.prior_breaks.isin([1,2]) & frame.history_no_timeout & frame.o_substitutions.notna()].copy()
    result['outcome_eligibility']={'total':len(outcomes),'games':int(outcomes.game.nunique()),
        'current_timeout_points_included':int(outcomes.current_timeout.sum()),
        'by_season':outcomes.groupby('season').size().to_dict(),
        'definition':'Known next/previous lineups, no timeout in prior break history; current-point timeouts retained. Scored outcomes only.'}
    result['outcome_rates']=summaries(outcomes,['season','prior_breaks','sub_group_requested'])
    result['outcome_by_workload']=summaries(outcomes,['joint_workload','sub_group_requested'])
    result['models']={
       'all_seasons':outcome_model(outcomes),
       '2026':outcome_model(outcomes[outcomes.season==2026]),
       'no_injury_sensitivity':outcome_model(outcomes[~outcomes.injury_either_point]),
       'rolling_timeout_sensitivity':outcome_model(outcomes[outcomes.no_timeout_pair]),
       'joint_workload_interaction':outcome_model(outcomes,interaction=True),
       'original_player_returned':outcome_model(outcomes[(outcomes.prior_breaks==2)&outcomes.sat_full_point_eligible],returning=True)}
    # Store every calculated table, including nonsignificant comparisons.
    target=HERE/'followup_results.json'
    dump(target,result)
    print(json.dumps({'stage_2026':result['stage_2026']['linked'],
                      'year_significant':[r for r in result['year_comparison']['adjacent_year_contrasts'] if r['significant_05_holm']],
                      'workload':result['workload_associations_2026'],
                      'models':{k:{'status':v['status'],'diagnostics':v.get('diagnostics'),
                                 'coefficients':v.get('coefficients'),'joint':v.get('substitution_joint_test'),
                                 'workload_interactions':v.get('workload_interactions')}
                                 for k,v in result['models'].items()}},indent=2))


if __name__=='__main__':
    main()

"""Season trends after the pull rule change and adjusted next-point outcomes."""
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from scipy.linalg import qr

from followup_stats import add_holm, coefficient, fit_cluster_ols, wald


HERE = Path(__file__).resolve().parent
GROUPS = ('0', '1-3', '4-6', '7')


def indicators(data, columns):
    return pd.get_dummies(data[columns].astype(str), drop_first=True, dtype=float)


def fit(data, outcome, numeric, fixed):
    # Keep each coefficient of interest. Remove only redundant nuisance dummies
    # (some franchises face a limited set of opponents).
    x = pd.DataFrame({'intercept': 1.0, **numeric}, index=data.index)
    dummies = indicators(data, fixed)
    base, _ = np.linalg.qr(x.to_numpy())
    residual = dummies.to_numpy() - base @ (base.T @ dummies.to_numpy())
    _, r, piv = qr(residual, mode='economic', pivoting=True)
    rank = int((np.abs(r.diagonal()) > 1e-8).sum())
    x = pd.concat([x, dummies.iloc[:, sorted(piv[:rank])]], axis=1)
    b, c, diag = fit_cluster_ols(x, data[outcome], data.game)
    if diag['rank'] != len(x.columns):
        raise ValueError('An effect of interest is not identifiable in this sample')
    return b, c, diag, list(x.columns)


def season_trends(points, adjusted):
    out = []
    for stage in (0, 1):
        d = points.loc[points.linked_no_timeout & points.season.between(2023, 2026)
                       & points.prior_breaks.eq(stage)]
        numeric = {'year': d.season - 2023}
        if adjusted:
            numeric.update(score=d.score_margin_receiving, minutes_left=(720-d.elapsed)/60)
            model = fit(d, 'break', numeric, ['receiving_team', 'pulling_team', 'quarter'])
        else:
            x = pd.DataFrame({'intercept': 1., **numeric}, index=d.index)
            model = (*fit_cluster_ols(x, d['break'], d.game), list(x.columns))
        b, cov, diag, names = model
        result = coefficient(b, cov, diag, names, 'year')
        result.update(prior_breaks=stage, points=len(d), games=diag['games'])
        out.append(result)
    return add_holm(out)


def pregame_history(points):
    """Offense/defense form and rotation breadth, using earlier dates only."""
    records = json.loads((HERE / 'artifacts/followup_points.json').read_text())
    starts = defaultdict(Counter)
    for pt in records:
        if pt['outcome'] == 'goal':
            side = pt['receiver']
            line = pt[side]['start_line']
            if line and len(set(line)) == 7:
                starts[pt['game'], pt[side+'_team']].update(line)
    offense = points.groupby(['season','game','receiving_team']).hold.agg(['sum','size'])
    defense = points.groupby(['season','game','pulling_team'])['break'].agg(['sum','size'])
    history = offense.join(defense.rename_axis(offense.index.names), lsuffix='_o', rsuffix='_d').reset_index()
    history = history.rename(columns={'receiving_team':'team'}).sort_values(['season','team','game'])
    history['date'] = history.game.str[:10]
    if history.duplicated(['season','team','date']).any():
        raise ValueError('Same-day games require an explicit ordering before calculating team history')
    rotation = []
    for row in history.itertuples():
        counts = np.array(list(starts[row.game, row.team].values()), float)
        n = counts.sum()/7
        rotation.append(1 / np.square(counts / counts.sum()).sum() if n >= 5 and n >= .8*row.size_o else np.nan)
    history['rotation'] = rotation
    by_team = history.groupby(['season','team'], sort=False)
    for side in ('o','d'):
        successes = by_team['sum_'+side].cumsum() - history['sum_'+side]
        chances = by_team['size_'+side].cumsum() - history['size_'+side]
        history['form_'+side] = successes / chances.replace(0,np.nan)
    history['depth'] = by_team.rotation.transform(lambda g:g.shift().rolling(3, min_periods=1).mean())
    return history


def lineup_fit(z, use_weather, use_franchise=True):
    terms = ['prior_point_seconds','prior_total_throws','prior_possessions','elapsed','score_margin_receiving',
             'form_o','form_d','depth']
    if use_weather:
        terms += ['along_field_mph','across_field_mph']
    z = z.dropna(subset=terms)
    numeric = {f'change_{g}':z.sub_group_requested.eq(g).astype(float) for g in GROUPS[1:]}
    numeric.update(after_two=z.prior_breaks.eq(2).astype(float),home=z.home_receiving.astype(float),
                   score=z.score_margin_receiving,minutes_left=(720-z.elapsed)/60,
                   point_minutes=z.prior_point_seconds/60,log_throws=np.log1p(z.prior_total_throws),
                   log_possessions=np.log1p(z.prior_possessions),offensive_form=z.form_o,
                   opponent_defensive_form=z.form_d,prior_rotation_size=z.depth)
    if use_weather:
        numeric.update(lengthwise_wind=z.along_field_mph, crosswind=z.across_field_mph,
                       indoors=z.weather_status.eq('indoor').astype(float))
    fixed = ['season','quarter'] + (['receiving_team','pulling_team'] if use_franchise else [])
    b,c,diag,names = fit(z,'hold',numeric,fixed)
    names_to_fit = [f'change_{g}' for g in GROUPS[1:]]
    effects = add_holm([coefficient(b,c,diag,names,name) for name in names_to_fit])
    pairwise = []
    for baseline, other in combinations(GROUPS,2):
        weights = np.zeros(len(b))
        weights[names.index('change_'+other)] = 1.
        if baseline != '0':
            weights[names.index('change_'+baseline)] = -1.
        diff = weights @ b
        se = np.sqrt(weights@c@weights)
        pairwise.append({'baseline':baseline,'other':other,'gap_pp':100*diff,
                         'p_value':2*stats.t.sf(abs(diff/se),diag['df'])})
    raw = z.groupby('sub_group_requested').hold.agg(['size','sum','mean']).to_dict('index')
    return {'n':len(z),'games':diag['games'],'indoor_games':z.loc[z.weather_status.eq('indoor'),'game'].nunique(),
            'raw':raw,'against_no_changes':effects,'all_six_comparisons':add_holm(pairwise),
            'joint':wald(b,c,[names.index(name) for name in names_to_fit],diag['df'])}


def main():
    f = pd.read_csv(HERE/'artifacts/followup_decision_points.csv',low_memory=False)
    assert f.point_id.is_unique
    w = pd.read_csv(HERE/'wind/game_wind.csv').rename(columns={'game_id':'game'})
    assert set(w.game)==set(f.game) and w.game.is_unique
    h = pregame_history(f)
    z = f.loc[f.prior_breaks.isin([1,2]) & f.history_no_timeout & f.o_substitutions.notna()].copy()
    z = z.merge(h[['game','team','form_o','depth']].rename(columns={'team':'receiving_team'}),
                on=['game','receiving_team'],validate='many_to_one')
    z = z.merge(h[['game','team','form_d']].rename(columns={'team':'pulling_team'}),
                on=['game','pulling_team'],validate='many_to_one')
    z = z.merge(w[['game','weather_status','along_field_mph','across_field_mph']],on='game',validate='many_to_one')
    ptmeta = json.loads((HERE/'artifacts/followup_points.json').read_text())
    between_timeouts = {p['point_id'] for p in ptmeta if p['between_timeout']}
    z = z.loc[~z.point_id.isin(between_timeouts)].copy()
    home = {p['game']:p['home_team'] for p in ptmeta}
    z['home_receiving'] = z.receiving_team.eq(z.game.map(home))
    matched = z[z.weather_status.isin(['outdoor_matched','indoor'])]
    result = {'method':'Linear probability models, uncertainty clustered by game. Two year slopes and three '
                      'lineup contrasts against keeping seven use separate Holm corrections. Year is continuous.',
              'year_sample':'2023–2026 linked timeout-free scored points; stages are fitted separately.',
              'lineup_sample':'2021–2026 after one or two breaks; earlier break histories have no recorded timeout. '
                              'Exclude separately logged between-point timeouts before the next start; none were flagged in this export. '
                              'Keep the point if a timeout is called during play after the next lineup is chosen. '
                              'Known substitutions, prior workload and prior-game covariates required.',
              'controls':'Season, quarter, clock, score, receiving at home, stage, last point seconds, throws, possessions, '
                         'receiving/pulling franchise effects, current-season hold and opponent break rates through earlier games, '
                         'offensive rotation breadth, unsigned along-field and cross-field wind at game start, indoor status.',
              'depth':'Mean effective number of offensive starters over the previous three games in the same season, '
                      'using prior games with at least five and at least 80% identified offensive starting sevens. '
                      'Rotation breadth measures usage, not bench talent.',
              'year_primary':season_trends(f,True),'year_unadjusted':season_trends(f,False),
              'lineup_primary':lineup_fit(matched,True),
              'sensitivity_without_weather':lineup_fit(z,False),
              'sensitivity_without_franchise_indicators':lineup_fit(matched,True,False)}
    (HERE/'presentation_regressions.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()

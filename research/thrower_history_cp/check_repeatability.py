"""Freeze early-season history and check performance in later validation games."""
from __future__ import annotations

import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import xgboost as xgb

from modeling_data import HERE, eligible_throws, read_exports, sha256
from modeling_evaluation import paired_game_bootstrap, score
from modeling_models import predict_c1
from run_xgboost import benchmark_predictions
from xgboost_models import apply_fallback, matrix

KEYS = ['GameID', 'throw_sig_id']
FOLDER = HERE / 'artifacts' / 'repeatability'
HISTORY = ['research_prior_n', 'research_prior_games', 'research_prior_residual_sum',
           'research_latest_history_date']


def freeze_history(fit, assessment, history_end='2026-06-14', assessment_end='2026-07-05'):
    if not fit.research_split.eq('fit').all() or not fit.research_date.le(history_end).all():
        raise ValueError('History must use fitting-period games only')
    if (not assessment.research_split.eq('validation').all()
            or not assessment.research_date.gt(history_end).all()
            or not assessment.research_date.le(assessment_end).all()):
        raise ValueError('Assessment must use the declared validation period only')
    known = fit.loc[fit.research_player_id.ne('')].copy()
    known['research_residual'] = known.research_y - known.cp
    players = known.groupby('research_player_id', as_index=False).agg(
        research_prior_n=('research_y', 'size'),
        research_prior_games=('GameID', 'nunique'),
        research_prior_residual_sum=('research_residual', 'sum'),
        research_latest_history_date=('research_date', 'max'))
    players['research_early_group'] = np.where(players.research_prior_residual_sum.gt(1e-12),
                                               'above', 'at_or_below')
    frozen = assessment.drop(columns=HISTORY + ['research_early_group'], errors='ignore').merge(
        players, on='research_player_id', how='left', sort=False, validate='many_to_one')
    for col in HISTORY[:3]:
        frozen[col] = frozen[col].fillna(0)
    frozen['research_early_group'] = frozen.research_early_group.fillna('no_history')
    frozen['research_latest_history_date'] = frozen.research_latest_history_date.fillna('')
    for col in HISTORY[:2]:
        frozen[col] = frozen[col].astype(int)
    if not frozen.loc[frozen.research_prior_n.gt(0), 'research_latest_history_date'].le(history_end).all():
        raise AssertionError('A later outcome entered frozen history')
    pd.testing.assert_frame_equal(frozen[KEYS].reset_index(drop=True), assessment[KEYS].reset_index(drop=True))
    return frozen, players


def group_contrast(frame, prediction, cluster_column, replicates, seed):
    """Compare later residual rates; groups were assigned before assessment."""
    keep = frame.research_early_group.isin(['above', 'at_or_below'])
    rows = frame.loc[keep]
    high = rows.research_early_group.eq('above').to_numpy()
    residual = rows.research_y.to_numpy(float) - np.asarray(prediction)[keep]
    totals = pd.DataFrame({'cluster': rows[cluster_column].to_numpy(),
                           'high_n': high.astype(int), 'low_n': (~high).astype(int),
                           'high_sum': residual * high, 'low_sum': residual * (~high)}).groupby('cluster').sum()
    n = len(totals)
    weights = np.random.default_rng(seed).multinomial(n, np.full(n, 1 / n), size=replicates)
    sampled = weights @ totals[['high_n', 'low_n', 'high_sum', 'low_sum']].to_numpy()
    valid = (sampled[:, 0] > 0) & (sampled[:, 1] > 0)
    if valid.mean() < .95:
        raise ValueError('Too few bootstrap samples retain both groups')
    differences = sampled[valid, 2] / sampled[valid, 0] - sampled[valid, 3] / sampled[valid, 1]
    point = residual[high].mean() - residual[~high].mean()
    return {'difference_percentage_points': float(100 * point),
            'interval_95_percentage_points': (100 * np.quantile(differences, [.025, .975])).tolist(),
            'clusters': n, 'valid_replicates': int(valid.sum()),
            'direction': 'Earlier above-xCP group minus earlier at-or-below-xCP group; positive favors persistence'}


def prediction_comparison(frame, new, reference, unit, protocol):
    column = 'GameID' if unit == 'game' else 'research_player_id'
    # Unknown throwers receive the same fallback in each pair; separate their
    # cluster by game so distinct unidentified players are not pooled together.
    clusters = frame[column].astype(str).copy()
    if unit == 'player':
        clusters = clusters.where(clusters.ne(''), 'unknown_in_' + frame.GameID.astype(str))
    result = paired_game_bootstrap(frame.research_y.to_numpy(), new, reference, clusters.to_numpy(),
                                   protocol['bootstrap_replicates'], protocol['bootstrap_seed'])
    result['clusters'] = result.pop('games')
    result['cluster_unit'] = unit
    if unit == 'player':
        for metric in result['metrics'].values():
            metric['cluster_bootstrap_95_interval'] = metric.pop('game_bootstrap_95_interval')
            metric['equal_cluster_weight_difference'] = metric.pop('equal_game_weight_difference')
            metric['equal_cluster_weight_95_interval'] = metric.pop('equal_game_weight_95_interval')
    result['limitation'] = ('Exploratory validation interval conditional on fitted models and fixed earlier history. '
                           f'Resampling {unit}s separately does not jointly account for game and player dependence.')
    return result


def summarize_groups(frame, players, predictions):
    result = {}
    for group in ['above', 'at_or_below', 'no_history']:
        mask = frame.research_early_group.eq(group).to_numpy()
        rows = frame.loc[mask]
        active_ids = rows.loc[rows.research_player_id.ne(''), 'research_player_id'].unique()
        historical = players.loc[players.research_player_id.isin(active_ids)]
        prior_n = int(historical.research_prior_n.sum())
        per_player = rows.loc[rows.research_player_id.ne('')].drop_duplicates('research_player_id')
        result[group] = {
            'players_assigned_from_fitting': int(players.research_early_group.eq(group).sum()),
            'named_players_in_validation': len(active_ids), 'validation_throws': len(rows),
            'validation_games': int(rows.GameID.nunique()), 'prior_throws_for_returning_players': prior_n,
            'median_prior_throws_per_returning_player': float(per_player.research_prior_n.median()) if len(per_player) else None,
            'returning_players_with_fewer_than_50_prior_throws': int(per_player.research_prior_n.lt(50).sum()),
            'earlier_above_xcp_percentage_points': float(100 * historical.research_prior_residual_sum.sum() / prior_n) if prior_n else None,
            'later_above_xcp_percentage_points': float(100 * (rows.research_y - rows.cp).mean()),
            'later_above_X0_percentage_points': float(100 * (rows.research_y.to_numpy() - predictions['X0'][mask]).mean()),
            'later_mean_xcp': float(rows.cp.mean()), 'later_completion_credit_rate': float(rows.research_y.mean()),
        }
    return result


def write_report(result):
    groups, scores = result['groups'], result['scores']
    lines = ['# Does earlier above-xCP performance carry forward?', '',
             'Plain-language question: if a thrower did better than xCP expected in earlier games, '
             'should we expect them to keep doing better in later games?', '',
             'This quick check fixes each player’s history at **June 14, 2026** and assesses the existing '
             '**15,737 validation throws in 29 games**, June 15–July 5. It reuses the saved models and settings. '
             'No new model was fitted or tuned, and no final-test games were predicted or scored.', '',
             'Groups were assigned solely from earlier outcome-minus-original-xCP totals. All history lengths '
             'were retained. Later performance is measured on eligible attempted throws with their recorded xCP. '
             'The confirmed thrower completion-credit definition is unchanged.', '',
             '| Earlier group | Players appearing later | Later throws | Earlier performance above xCP | Later performance above xCP |',
             '|---|---:|---:|---:|---:|']
    labels = {'above': 'Above xCP through June 14', 'at_or_below': 'At or below xCP through June 14', 'no_history': 'No eligible earlier history / unknown'}
    for key, row in groups.items():
        early = row['earlier_above_xcp_percentage_points']
        early_text = '—' if early is None else f'{early:+.2f} pp'
        lines.append(f"| {labels[key]} | {row['named_players_in_validation']} | {row['validation_throws']:,} | "
                     f"{early_text} | {row['later_above_xcp_percentage_points']:+.2f} pp |")
    lines.extend(['', 'Each rate weights throws equally. The earlier rates use the fitting-period throws of the '
                  'players who appeared in validation. Players with longer histories therefore contribute more to '
                  'those earlier rates. The reported early-to-later changes are descriptive; their ratio does not '
                  'estimate the percentage of skill that persists.', '',
                  '| Later comparison: earlier above group minus at-or-below group | Difference | 95% interval resampling games | 95% interval resampling players |',
                  '|---|---:|---:|---:|'])
    for baseline, row in result['group_contrasts'].items():
        g, p = row['game'], row['player']
        lo, hi = g['interval_95_percentage_points']
        pl, ph = p['interval_95_percentage_points']
        lines.append(f"| Outcome minus {baseline} | {g['difference_percentage_points']:+.2f} pp | "
                     f"[{lo:+.2f}, {hi:+.2f}] | [{pl:+.2f}, {ph:+.2f}] |")
    lines.extend(['', 'X0 is the existing flexible xCP-only recalibration. Its contrast checks whether the result '
                  'also appears after adjusting the common xCP curve. Both kinds of interval use 10,000 resamples '
                  'and fixed earlier group assignments. Game and player intervals are separate sensitivity checks.', '',
                  '## Do the saved models still benefit from fixed earlier history?', '',
                  'All model history features are frozen at June 14 throughout validation. A and B use no history; '
                  'X0 is the xCP-only XGBoost model; X1 adds history length; X2 adds performance history. '
                  'C1 is the earlier simple history model. Lower log loss and Brier score are better.', '',
                  '| Model | Log loss | Brier score |', '|---|---:|---:|'])
    for key, row in scores.items():
        lines.append(f"| {key} | {row['log_loss']:.6f} | {row['brier']:.6f} |")
    lines.extend(['', '| Comparison (first minus second) | Log-loss difference | 95% interval resampling games | 95% interval resampling players |',
                  '|---|---:|---:|---:|'])
    for key, comparison in result['model_contrasts'].items():
        g, p = comparison['game']['metrics']['log_loss'], comparison['player']['metrics']['log_loss']
        lo, hi = g['game_bootstrap_95_interval']
        pl, ph = p['cluster_bootstrap_95_interval']
        lines.append(f"| {key.replace('_minus_', ' − ')} | {g['difference']:+.6f} | "
                     f"[{lo:+.6f}, {hi:+.6f}] | [{pl:+.6f}, {ph:+.6f}] |")
    equal = result['model_contrasts']['X2_frozen_minus_X1_frozen']['player']['metrics']['log_loss']
    el, eh = equal['equal_cluster_weight_95_interval']
    lines.extend(['', 'The primary scores weight every throw equally, so high-volume players contribute more. '
                  'As an exploratory weighting sensitivity, averaging the loss difference within each player cluster '
                  'and then giving clusters equal weight produced an X2-minus-X1 difference of '
                  f"**{equal['equal_cluster_weight_difference']:+.6f}**, with a player-bootstrap interval of "
                  f"**[{el:+.6f}, {eh:+.6f}]**. This check shows no clear gain for the equally weighted player average. "
                  'Unknown-thrower rows form separate clusters by game and use identical fallback probabilities. '
                  'The result limits how strongly the aggregate improvement supports individual-player forecasting.'])
    lines.extend(['', '## What this establishes', '',
                  'This is an exploratory check on the same validation games already used in development. '
                  'Any improvement measures predictive information in earlier performance. Team roles, throw selection, '
                  'unrecorded context and sampling noise can contribute. Separately resampling games and players '
                  'does not jointly account for both dependence structures. Original xCP training exclusion of 2026 '
                  'remains unverified.', '',
                  'A practical use would be estimating how much confidence to place in a thrower’s previous CPOE '
                  'when projecting their performance on a specified set of throws. A useful individual projection '
                  'would need further validation of its accuracy and uncertainty. The present group comparison '
                  'does not provide reliable rankings or coaching decisions by itself.', '',
                  'Original probabilities, CPOE and earlier result files were preserved. New per-throw outputs '
                  'and the player-group assignments are under `artifacts/repeatability/`.', ''])
    (HERE / 'repeatability_results.md').write_text('\n'.join(lines))


def main():
    protocol_path = HERE / 'repeatability_protocol.json'
    protocol = json.loads(protocol_path.read_text())
    keep_paths = [HERE / name for name in ['modeling_results.json', 'modeling_results.md', 'validation_selection.json',
                  'xgboost_results.json', 'xgboost_results.md', 'history_comparison_results.json', 'history_comparison_results.md',
                  'artifacts/validation_predictions.csv.gz', 'artifacts/xgboost/validation_predictions.csv.gz',
                  'artifacts/xgboost/X0.ubj', 'artifacts/xgboost/X1.ubj', 'artifacts/xgboost/X2.ubj']]
    preserved = {str(path.relative_to(HERE)): sha256(path) for path in keep_paths}
    print('Verifying source data and freezing histories at June 14...', flush=True)
    throws, games, hashes = read_exports()
    eligible, audit = eligible_throws(throws, games)
    development = eligible.loc[eligible.research_split.isin(['fit', 'validation'])].copy()
    del eligible, throws, games
    fit = development.loc[development.research_split.eq('fit')]
    validation = development.loc[development.research_split.eq('validation')]
    if len(fit) != 43791 or len(validation) != 15737 or validation.GameID.nunique() != 29:
        raise AssertionError('The audited development cohort changed')
    frozen, players = freeze_history(fit, validation, protocol['history_end'], protocol['assessment_end'])
    original = benchmark_predictions(frozen, HERE / 'artifacts/validation_predictions.csv.gz')
    selection = json.loads((HERE / 'validation_selection.json').read_text())
    c = selection['coefficients']['C1']
    k = selection['c1_k']
    predictions = {'A': original['A'], 'B': original['B'],
                   'C1_frozen': predict_c1(frozen, [c['a'], c['b'], c['c'] / 100], k, original['B'])}
    for variant in ['X0', 'X1', 'X2']:
        booster = xgb.Booster(model_file=HERE / f'artifacts/xgboost/{variant}.ubj')
        p = booster.predict(matrix(frozen, variant, k)).astype(float)
        key = variant if variant == 'X0' else f'{variant}_frozen'
        predictions[key] = p if variant == 'X0' else apply_fallback(p, frozen, predictions['X0'])
    old_xgb = pd.read_csv(HERE / 'artifacts/xgboost/validation_predictions.csv.gz',
                           dtype={key: str for key in KEYS}).set_index(KEYS)
    order = pd.MultiIndex.from_frame(frozen[KEYS])
    np.testing.assert_allclose(predictions['X0'], old_xgb.loc[order, 'research_X0_probability'], rtol=0, atol=1e-14)
    contrasts = {baseline: {unit: group_contrast(frozen, predictions[model], column,
        protocol['bootstrap_replicates'], protocol['bootstrap_seed'])
        for unit, column in [('game', 'GameID'), ('player', 'research_player_id')]}
        for baseline, model in [('original_xCP', 'A'), ('X0', 'X0')]}
    model_contrasts = {f'{new}_minus_{ref}': {
        unit: prediction_comparison(frozen, predictions[new], predictions[ref], unit, protocol)
        for unit in ['game', 'player']} for new, ref in protocol['model_contrasts']}
    FOLDER.mkdir(parents=True, exist_ok=True)
    output = frozen[KEYS + ['research_date', 'research_player_id', 'cp', 'cpoe', 'research_y',
                            'research_early_group'] + HISTORY].copy()
    for model, p in predictions.items():
        output[f'research_repeatability_{model}_probability'] = p
        output[f'research_repeatability_{model}_outcome_minus_prediction'] = frozen.research_y.to_numpy() - p
    output.to_csv(FOLDER / 'validation_predictions.csv.gz', index=False, float_format='%.17g')
    players.to_csv(FOLDER / 'frozen_player_history.csv', index=False, float_format='%.17g')
    result = {'completed_at_utc': datetime.now(timezone.utc).isoformat(),
              'protocol_sha256': sha256(protocol_path), 'verified_export_sha256': hashes,
              'preserved_previous_output_sha256': preserved,
              'source_sha256': {name: sha256(HERE / name) for name in ['check_repeatability.py', 'test_repeatability.py',
                               'modeling_data.py', 'modeling_models.py', 'modeling_evaluation.py', 'xgboost_models.py']},
              'data': audit, 'groups': summarize_groups(frozen, players, predictions),
              'group_contrasts': contrasts, 'model_contrasts': model_contrasts,
              'scores': {key: score(frozen.research_y.to_numpy(), p) for key, p in predictions.items()},
              'test_predictions_produced': False, 'test_metrics_produced': False,
              'new_model_fits': 0, 'new_hyperparameter_trials': 0,
              'interpretation': protocol['interpretation']}
    for name, digest in preserved.items():
        if sha256(HERE / name) != digest:
            raise AssertionError(f'A prior result changed: {name}')
    (HERE / 'repeatability_results.json').write_text(json.dumps(result, indent=2) + '\n')
    write_report(result)
    print(json.dumps({'groups': result['groups'], 'group_contrasts': contrasts,
                      'frozen_log_loss': {k: s['log_loss'] for k, s in result['scores'].items()}}, indent=2), flush=True)


if __name__ == '__main__':
    main()

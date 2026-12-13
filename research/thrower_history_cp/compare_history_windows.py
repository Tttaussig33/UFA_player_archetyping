"""Compare two player-history windows without scoring the reserved test games.

Run: .venv/bin/python research/thrower_history_cp/compare_history_windows.py
"""
from __future__ import annotations

import json
import os
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy.special import expit

from modeling_data import HERE, ROOT, build_history, eligible_throws, read_exports, sha256
from modeling_evaluation import calibration_table, paired_game_bootstrap, score
from modeling_models import c1_design, fit_c2, fit_logistic, predict_c1, predict_c2_online, xcp_design

KEYS = ['GameID', 'throw_sig_id']
HISTORY_COLUMNS = ['research_prior_n', 'research_prior_games', 'research_prior_residual_sum',
                   'research_latest_history_date']


def history_windows(eligible):
    """Discard test targets before any model fitting or posterior replay."""
    development = eligible.loc[eligible.research_split.ne('test')].copy()
    if not development.research_date.le('2026-07-05').all():
        raise AssertionError('A later game entered the development pipeline')
    only_2026 = development.loc[development.Year.astype(str).eq('2026')].copy()
    frames = {'2026_only': build_history(only_2026).reset_index(drop=True),
              'all_seasons': build_history(development).reset_index(drop=True)}
    target_columns = KEYS + ['cp', 'cpoe', 'research_y', 'research_date', 'research_split']
    for split in ['fit', 'validation']:
        left = frames['2026_only'].loc[frames['2026_only'].research_split.eq(split), target_columns].reset_index(drop=True)
        right = frames['all_seasons'].loc[frames['all_seasons'].research_split.eq(split), target_columns].reset_index(drop=True)
        pd.testing.assert_frame_equal(left, right)
    return frames


def load_comparison():
    throws, games, hashes = read_exports()
    eligible, _ = eligible_throws(throws, games, seasons=range(2021, 2027), strict_coordinates=False)
    audit = json.loads((HERE / 'audit.json').read_text())
    counts = {}
    for year, rows in eligible.groupby('Year', sort=True):
        observed = {'throws': len(rows), 'games': int(rows.GameID.nunique()),
                    'unknown_thrower_attempts': int(rows.research_player_id.eq('').sum())}
        expected = audit['cohort_counts']['distance_ge_1_5_cp'][str(year)]
        if observed['throws'] != expected['throws'] or observed['games'] != expected['games']:
            raise AssertionError(f'Eligibility differs from original audit in {year}')
        counts[str(year)] = observed
    older = eligible.loc[eligible.Year.astype(int).lt(2026)]
    current = eligible.loc[eligible.Year.astype(str).eq('2026')]
    expected_splits = {'fit': (43791, 80), 'validation': (15737, 29), 'test': (18158, 33)}
    split_counts = {}
    for split, (n, g) in expected_splits.items():
        rows = current.loc[current.research_split.eq(split)]
        if len(rows) != n or rows.GameID.nunique() != g:
            raise AssertionError(f'Changed 2026 {split} targets')
        split_counts[split] = {'throws': n, 'games': g}
    older_ids = set(older.loc[older.research_player_id.ne(''), 'research_player_id'])
    current_ids = set(current.loc[current.research_player_id.ne(''), 'research_player_id'])
    details = {'verified_export_sha256': hashes, 'eligible_by_year': counts,
               '2026_splits': split_counts, 'older_eligible_attempts': len(older),
               'older_attempts_linked_to_2026_throwers': int(older.research_player_id.isin(current_ids).sum()),
               'named_2026_throwers': len(current_ids),
               'named_2026_throwers_with_prior_seasons': len(current_ids & older_ids),
               'older_prediction_provenance': 'Unverified; potentially in-sample xCP predictions'}
    return history_windows(eligible), details


def history_coverage(frame):
    result = {}
    for split in ['fit', 'validation']:
        rows = frame.loc[frame.research_split.eq(split)]
        named = rows.loc[rows.research_player_id.ne('')]
        player_games = named.drop_duplicates(['research_player_id', 'GameID'])
        result[split] = {
            'throws': len(rows), 'named_thrower_attempts': len(named),
            'named_attempts_with_history': int(named.research_prior_n.gt(0).sum()),
            'named_attempt_history_percent': float(100 * named.research_prior_n.gt(0).mean()),
            'fallback_attempts': int(rows.research_prior_n.eq(0).sum()),
            'median_prior_attempts_per_player_game': float(player_games.research_prior_n.median()),
            'median_prior_games_per_player_game': float(player_games.research_prior_games.median())}
    return result


def c1_window(frame, b, grid):
    fit = frame.loc[frame.research_split.eq('fit')]
    validation = frame.loc[frame.research_split.eq('validation')]
    if not fit.Year.astype(str).eq('2026').all():
        raise AssertionError('Older throws entered C1 fitting targets')
    baseline = expit(xcp_design(validation) @ b)
    fits, predictions = [], {}
    for k in grid:
        beta, diagnostic = fit_logistic(c1_design(fit, k), fit.research_y.to_numpy(), [*b, 0])
        p = predict_c1(validation, beta, k, baseline)
        metrics = score(validation.research_y.to_numpy(), p)
        fits.append({'k': k, 'coefficients': {'a': float(beta[0]), 'b': float(beta[1]),
                                              'c': float(100 * beta[2])},
                     'validation': metrics, 'fit_diagnostics': diagnostic})
        predictions[k] = p
    minimum = min(row['validation']['log_loss'] for row in fits)
    k = max(row['k'] for row in fits if row['validation']['log_loss'] <= minimum + 1e-10)
    return fits, predictions, k


def c2_at_order(frame, parameters, b, order):
    fallback = np.full(len(frame), np.nan)
    mask = frame.research_split.eq('validation').to_numpy()
    fallback[mask] = expit(xcp_design(frame.loc[mask]) @ b)
    predictions = predict_c2_online(frame, parameters, order, fallback)
    return predictions[mask]


def c2_history_windows(frames, parameters, b, orders, tolerance):
    """Choose quadrature accuracy by probability agreement, before scoring outcomes."""
    previous, diagnostics = {}, []
    for order in orders:
        print(f'Checking C2 history predictions with {order} integration points...', flush=True)
        current = {window: c2_at_order(frame, parameters, b, order) for window, frame in frames.items()}
        if previous:
            errors = {window: float(np.max(np.abs(current[window] - previous[window]))) for window in frames}
            diagnostics.append({'lower_order': previous_order, 'higher_order': order,
                                'max_absolute_probability_difference': errors})
            if max(errors.values()) <= tolerance:
                return current, order, diagnostics
        previous, previous_order = current, order
    raise RuntimeError('Long-history posterior integration failed the declared convergence tolerance')


def verify_original_predictions(validation, probabilities, reference_path):
    old = pd.read_csv(reference_path, keep_default_na=False).set_index(KEYS).sort_index()
    new = validation.set_index(KEYS).sort_index()
    pd.testing.assert_index_equal(old.index, new.index)
    pd.testing.assert_frame_equal(old[['cp', 'cpoe', 'research_y']], new[['cp', 'cpoe', 'research_y']])
    differences = {}
    for original, current in [('A', 'A'), ('B', 'B'), ('C1', 'C1_2026'), ('C2', 'C2_2026')]:
        indexed = pd.Series(probabilities[current], index=pd.MultiIndex.from_frame(validation[KEYS])).sort_index()
        error = float(np.max(np.abs(indexed.to_numpy() - old[f'research_{original}_probability'].to_numpy())))
        differences[current] = error
        if error > 1e-7:
            raise AssertionError(f'2026-only predictions no longer reproduce the first run: {current}, {error}')
    return differences


def plot_comparison(comparisons, path):
    cache = path.parent / 'matplotlib-cache'
    cache.mkdir(exist_ok=True)
    os.environ.setdefault('MPLCONFIGDIR', str(cache))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    labels = ['C1: each history window’s selected k', 'C1: original k for both windows', 'C2: same population parameters']
    keys = ['C1_all_minus_2026', 'C1_fixed_k_all_minus_2026', 'C2_all_minus_2026']
    fig, ax = plt.subplots(figsize=(10, 4.8), constrained_layout=True)
    for index, (key, label) in enumerate(zip(keys, labels)):
        metric = comparisons[key]['metrics']['log_loss']
        low, high = metric['game_bootstrap_95_interval']
        y = 2 - index
        ax.hlines(y, low, high, color='#1864ab', linewidth=2)
        ax.plot(metric['difference'], y, 'o', color='#1864ab', markersize=7)
    ax.axvline(0, color='#666666', linestyle='--', linewidth=1)
    ax.set_yticks([2, 1, 0], labels)
    ax.set_ylim(-.6, 2.6)
    ax.set_xlabel('Validation log-loss difference: all-seasons history minus 2026-only\nNegative favors all-seasons history')
    ax.set_title('Does adding older seasons improve predictions?\n95% paired whole-game bootstrap intervals • 29 validation games', pad=15)
    ax.grid(axis='x', alpha=.2)
    fig.savefig(path, dpi=180)
    plt.close(fig)


def write_report(result):
    labels = {'A': 'Original xCP', 'B': 'General recalibration', 'C1_2026': 'C1 — 2026 history',
              'C1_all': 'C1 — all earlier seasons', 'C2_2026': 'C2 — 2026 history',
              'C2_all': 'C2 — all earlier seasons'}
    data, selection = result['data'], result['selection']
    c1_change = result['comparisons']['C1_all_minus_2026']['metrics']['log_loss']['difference']
    c2_change = result['comparisons']['C2_all_minus_2026']['metrics']['log_loss']['difference']
    opening = (f"**{labels[selection['preferred_model']]} remains the preferred development model.** "
               f"Adding older seasons {'increased' if c1_change > 0 else 'decreased'} validation log loss "
               f"by {abs(c1_change):.6f} for C1 and {'increased' if c2_change > 0 else 'decreased'} it "
               f"by {abs(c2_change):.6f} for C2. The main comparison intervals below show the remaining uncertainty.")
    lines = ['# Comparing player history across seasons', '', opening, '',
             'This comparison adds earlier seasons to player history while keeping the 2026 fitting and validation '
             'throws identical. The original first-run files are preserved. The 18,158 throws in the 33-game final '
             'test period remain unscored.', '',
             f"The older history pool contains **{data['older_eligible_attempts']:,} eligible throws from 2021–2025**. "
             f"Of those, {data['older_attempts_linked_to_2026_throwers']:,} belong to players appearing in 2026. "
             f"Earlier-season history is available for **{data['named_2026_throwers_with_prior_seasons']} of "
             f"{data['named_2026_throwers']} named 2026 throwers**.", '',
             '## What changed', '',
             'The 2026-only version resets history at the start of the season. The all-seasons version uses eligible '
             'earlier throws from 2021 onward, with equal weight and no recency adjustment. Both versions exclude '
             'the current game and all other games on the same date from history. Player identity uses stable IDs.', '',
             'C1 refits its coefficients on the same 43,791 2026 fitting throws for each history window and selects k '
             'from the same grid. C2 uses identical population parameters fitted on those 2026 throws; older games '
             'update only the individual player posterior. C2 assumes a persistent player adjustment across the '
             'history window. This stage does not fit population parameters on older seasons.', '',
             '## Validation results', '',
             'All models are scored on the same 15,737 throws in 29 games from the June 15–July 5 validation period. '
             'Lower scores are better. These data are also used for model selection.', '',
             '| Model | Log loss | Brier score | Mean prediction |', '|---|---:|---:|---:|']
    for key, metric in result['validation_scores'].items():
        lines.append(f"| {labels[key]} | {metric['log_loss']:.6f} | {metric['brier']:.6f} | {100*metric['mean_prediction']:.2f}% |")
    lines.extend(['', f"C1 selected k = {selection['c1_k']['2026_only']} for 2026-only history and "
                  f"k = {selection['c1_k']['all_seasons']} for all-seasons history. "
                  f"The lowest validation log loss among the history candidates came from **{labels[selection['history_candidate']]}**. "
                  f"Including B, the preferred development model is **{labels[selection['preferred_model']]}**.", '',
                  'A setting at the edge of the grid is the best among the tested values; it does not establish '
                  'the optimum. The fitted history coefficient also changes with k.', '',
                  '## Direct history-window comparison', '',
                  'Each difference is all-seasons minus 2026-only. Negative values favor adding older seasons. '
                  'Intervals come from 10,000 paired whole-game bootstrap samples with each throw weighted equally. '
                  'They describe validation uncertainty conditional on fitted models and histories; model selection '
                  'and repeated players across games limit a confirmatory interpretation.', '',
                  '| Comparison | Log-loss difference | 95% game-bootstrap interval |', '|---|---:|---:|'])
    comparison_labels = {'C1_all_minus_2026': 'C1, separately selected k',
                         'C1_fixed_k_all_minus_2026': f"C1, k = {result['original_selected_k']} for both",
                         'C2_all_minus_2026': 'C2, same population parameters'}
    for key, label in comparison_labels.items():
        metric = result['comparisons'][key]['metrics']['log_loss']
        low, high = metric['game_bootstrap_95_interval']
        lines.append(f"| {label} | {metric['difference']:+.6f} | [{low:+.6f}, {high:+.6f}] |")
    lines.extend(['', '## History coverage on validation throws', '',
                  '| History window | Named-thrower attempts with history | Median prior attempts per player-game | Throws using B fallback |',
                  '|---|---:|---:|---:|'])
    for window in ['2026_only', 'all_seasons']:
        row = result['history_coverage'][window]['validation']
        lines.append(f"| {window} | {row['named_attempt_history_percent']:.2f}% | {row['median_prior_attempts_per_player_game']:g} | {row['fallback_attempts']} |")
    lines.extend(['', '## C1 tuning comparison', '',
                  '| k | 2026-only log loss | All-seasons log loss |', '|---:|---:|---:|'])
    for left, right in zip(result['c1_grids']['2026_only'], result['c1_grids']['all_seasons']):
        lines.append(f"| {left['k']} | {left['validation']['log_loss']:.6f} | {right['validation']['log_loss']:.6f} |")
    lines.extend(['', '## Limits and next steps', '',
                  'The original xCP model’s exclusion of 2026 remains unverified. Older saved xCP values may come '
                  'from that model’s own training data. These results therefore test the usefulness of the available '
                  'historical predictions under the current assumption; they do not establish that the older errors '
                  'were measured on unseen throws.', '',
                  'This comparison is exploratory development work. Finish the planned flexible xCP-only calibration '
                  'and history-length checks before settling the final test specification. Any later recency or '
                  'season-specific changes must also be selected using development games. Keep the same reserved test cohort.', '',
                  '## Reproduction and saved outputs', '',
                  'Run `.venv/bin/python research/thrower_history_cp/compare_history_windows.py` from the project root. '
                  'The comparison protocol, export hashes, source-code hashes, fitted coefficients, numerical checks, '
                  'scores and uncertainty estimates are recorded in `history_comparison_results.json`.', '',
                  'Validation predictions, model-specific above-expected values, history features, calibration bins '
                  'and the comparison figure are saved under the Git-ignored `artifacts/history_comparison/` folder. '
                  'The original cp and cpoe values are retained. The first-run predictions reproduce within the '
                  'declared numerical tolerance.', ''])
    (HERE / 'history_comparison_results.md').write_text('\n'.join(lines))


def main():
    protocol_path = HERE / 'history_comparison_protocol.json'
    protocol = json.loads(protocol_path.read_text())
    base = json.loads((HERE / 'modeling_protocol.json').read_text())
    previous = json.loads((HERE / 'modeling_results.json').read_text())
    original_k = previous['selection']['c1_k']
    reference_path = HERE / 'artifacts/validation_predictions.csv.gz'
    preserve = [HERE / 'modeling_results.json', HERE / 'modeling_results.md',
                HERE / 'validation_selection.json', reference_path]
    before_hashes = {str(path.relative_to(HERE)): sha256(path) for path in preserve}
    output = HERE / 'artifacts/history_comparison'
    output.mkdir(parents=True, exist_ok=True)
    print('Verifying all-season eligibility and preserving the 2026 targets...', flush=True)
    frames, data = load_comparison()
    coverage = {window: history_coverage(frame) for window, frame in frames.items()}
    fit = frames['2026_only'].loc[frames['2026_only'].research_split.eq('fit')]
    validation = frames['2026_only'].loc[frames['2026_only'].research_split.eq('validation')].copy()
    b, b_diagnostic = fit_logistic(xcp_design(fit), fit.research_y.to_numpy(), [0, 1])
    b_valid = expit(xcp_design(validation) @ b)
    grids, c1_predictions, chosen = {}, {}, {}
    for window, frame in frames.items():
        print(f'Fitting C1 with {window} history...', flush=True)
        grids[window], c1_predictions[window], chosen[window] = c1_window(frame, b, base['c1_k_grid'])
        print(f'{window}: selected k={chosen[window]}', flush=True)
    print('Fitting common C2 population parameters on 2026 fitting rows only...', flush=True)
    c2, fit_order, c2_diagnostic = fit_c2(fit, b, base['quadrature_orders'],
                                        base['quadrature_mean_log_likelihood_tolerance'])
    c2_predictions, prediction_order, convergence = c2_history_windows(
        frames, c2, b, protocol['c2_prediction_orders'], protocol['c2_probability_convergence_tolerance'])
    probabilities = {'A': validation.cp.to_numpy(), 'B': b_valid,
                     'C1_2026': c1_predictions['2026_only'][chosen['2026_only']],
                     'C1_all': c1_predictions['all_seasons'][chosen['all_seasons']],
                     'C2_2026': c2_predictions['2026_only'], 'C2_all': c2_predictions['all_seasons']}
    reproduced = verify_original_predictions(validation, probabilities, reference_path)
    y = validation.research_y.to_numpy()
    scores = {key: score(y, p) for key, p in probabilities.items()}
    comparisons = {}
    pairs = [('C1_all_minus_2026', probabilities['C1_all'], probabilities['C1_2026']),
             ('C1_fixed_k_all_minus_2026', c1_predictions['all_seasons'][original_k], c1_predictions['2026_only'][original_k]),
             ('C2_all_minus_2026', probabilities['C2_all'], probabilities['C2_2026'])]
    pairs += [(key + '_minus_B', probabilities[key], b_valid) for key in ['C1_2026', 'C1_all', 'C2_2026', 'C2_all']]
    for label, new, reference in pairs:
        comparisons[label] = paired_game_bootstrap(y, new, reference, validation.GameID.to_numpy(),
                                                    base['bootstrap_replicates'], base['bootstrap_seed'])
    tie_order = ['C1_2026', 'C2_2026', 'C1_all', 'C2_all']
    minimum = min(scores[key]['log_loss'] for key in tie_order)
    best = next(key for key in tie_order if scores[key]['log_loss'] <= minimum + 1e-10)
    preferred = best if scores[best]['log_loss'] < scores['B']['log_loss'] - 1e-10 else 'B'
    saved = validation[KEYS + ['research_date', 'research_player_id', 'cp', 'cpoe', 'research_y']].copy()
    for window, frame in frames.items():
        targets = frame.loc[frame.research_split.eq('validation')]
        for column in HISTORY_COLUMNS:
            saved[column + '_' + window] = targets[column].to_numpy()
    for key, p in probabilities.items():
        saved[f'research_{key}_probability'] = p
        saved[f'research_{key}_outcome_minus_prediction'] = y - p
    saved['research_C1_all_fixed_k_probability'] = c1_predictions['all_seasons'][original_k]
    saved.to_csv(output / 'validation_predictions.csv.gz', index=False)
    calibration_table(y, probabilities, base['calibration_bin_edges']).to_csv(output / 'calibration.csv', index=False)
    for window, frame in frames.items():
        targets = frame.loc[frame.Year.astype(str).eq('2026')]
        targets[KEYS + ['research_date', 'research_player_id', 'research_split'] + HISTORY_COLUMNS].to_csv(
            output / f'development_history_{window}.csv.gz', index=False)
    plot_comparison(comparisons, output / 'history_comparison.png')
    for path in preserve:
        if sha256(path) != before_hashes[str(path.relative_to(HERE))]:
            raise AssertionError(f'Original run output changed: {path}')
    code_files = ['compare_history_windows.py', 'modeling_data.py', 'modeling_models.py',
                  'modeling_evaluation.py', 'test_modeling.py', 'test_history_windows.py']
    result = {'created_at_utc': datetime.now(timezone.utc).isoformat(), 'protocol': protocol,
              'protocol_sha256': sha256(protocol_path), 'base_protocol_sha256': sha256(HERE / 'modeling_protocol.json'),
              'original_run_file_sha256': before_hashes, 'original_selected_k': original_k,
              'code_sha256': {name: sha256(HERE / name) for name in code_files},
              'git_head_at_run': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
              'environment': {'python': platform.python_version(), 'numpy': np.__version__,
                              'pandas': pd.__version__, 'scipy': scipy.__version__},
              'data': data, 'history_coverage': coverage, 'validation_scores': scores,
              'comparisons': comparisons, 'c1_grids': grids,
              'selection': {'c1_k': chosen, 'history_candidate': best, 'preferred_model': preferred,
                            'c1_upper_grid_boundary': {window: k == max(base['c1_k_grid']) for window, k in chosen.items()}},
              'coefficients': {'B': {'a': float(b[0]), 'b': float(b[1])},
                               'C2': {'a': float(c2[0]), 'b': float(c2[1]), 'tau': float(c2[2])}},
              'diagnostics': {'B': b_diagnostic, 'C2_fit': c2_diagnostic, 'C2_fit_check_order': fit_order,
                              'C2_prediction_order': prediction_order, 'C2_prediction_convergence': convergence,
                              '2026_only_reproduction_max_abs_probability_difference': reproduced},
              'original_run_files_preserved': True, 'identical_2026_targets': True, 'test_scored': False}
    (HERE / 'history_comparison_results.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    write_report(result)
    print(json.dumps({'validation_scores': scores, 'selection': result['selection'],
                      'history_coverage': coverage, 'test_scored': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()

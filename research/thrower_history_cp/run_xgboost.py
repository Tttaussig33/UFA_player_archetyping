"""Run the declared XGBoost development comparison; never score final-test rows."""
from __future__ import annotations

import json
import platform
from datetime import datetime, timezone
from importlib.metadata import version

import numpy as np
import pandas as pd
import xgboost as xgb

from modeling_data import HERE, eligible_throws, read_exports, sha256
from modeling_evaluation import calibration_table, paired_game_bootstrap, score
from xgboost_models import (FEATURES, apply_fallback, chronological_folds, development_history,
                            fit_booster, matrix, no_history, tune_variant)
from xgboost_reporting import plot_results, write_report

KEYS = ['GameID', 'throw_sig_id']
ARTIFACTS = HERE / 'artifacts' / 'xgboost'


def benchmark_predictions(validation, path):
    old = pd.read_csv(path, dtype={key: str for key in KEYS}, keep_default_na=False).set_index(KEYS)
    new = validation.set_index(KEYS)
    if old.index.has_duplicates or set(old.index) != set(new.index):
        raise AssertionError('Validation throw identities differ from the original run')
    old = old.loc[new.index]
    for col in ['cp', 'cpoe', 'research_y']:
        np.testing.assert_allclose(old[col].to_numpy(float), new[col].to_numpy(float), rtol=0, atol=1e-14)
    return {'A': validation.cp.to_numpy(float),
            **{model: old[f'research_{model}_probability'].to_numpy(float) for model in ['B', 'C1']}}


def main():
    protocol_path = HERE / 'xgboost_protocol.json'
    protocol = json.loads(protocol_path.read_text())
    if protocol['features'] != FEATURES:
        raise AssertionError('Feature implementation differs from the saved protocol')
    preserved_paths = [HERE / name for name in ['modeling_results.json', 'modeling_results.md',
                       'validation_selection.json', 'history_comparison_results.json', 'history_comparison_results.md']]
    preserved_paths += [HERE / 'artifacts/validation_predictions.csv.gz']
    preserved = {str(path.relative_to(HERE)): sha256(path) for path in preserved_paths}
    protocol_hash = sha256(protocol_path)
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    print('Verifying exports and building 2026 development histories...', flush=True)
    throws, games, export_hashes = read_exports()
    eligible, audit = eligible_throws(throws, games)
    for split, (n, g) in protocol['expected_splits'].items():
        observed = audit['splits'][split]
        if (observed['throws'], observed['games']) != (n, g):
            raise AssertionError(f'Cohort mismatch: {split}')
    development = development_history(eligible, protocol['validation_end'])
    del eligible, throws, games
    fit = development.loc[development.research_split.eq('fit')].copy()
    folds = chronological_folds(fit, protocol['inner_folds'])
    selection, fallback_folds = {}, None
    for variant in FEATURES:
        details, inner_predictions, trials = tune_variant(variant, folds, protocol, fallback_folds)
        selection[variant] = details
        trials.to_csv(ARTIFACTS / f'{variant}_trials.csv', index=False)
        if variant == 'X0':
            fallback_folds = inner_predictions
    # Lock all settings before computing any outer-validation score.
    selection_time = datetime.now(timezone.utc).isoformat()
    (ARTIFACTS / 'locked_settings.json').write_text(json.dumps(
        {'locked_at_utc': selection_time, 'protocol_sha256': protocol_hash, 'selection': selection}, indent=2) + '\n')
    validation = development.loc[development.research_split.eq('validation')].copy()
    predictions = benchmark_predictions(validation, HERE / 'artifacts/validation_predictions.csv.gz')
    serialization_errors = {}
    print('Settings locked; fitting full models and evaluating the 29 validation games...', flush=True)
    for variant in FEATURES:
        booster = fit_booster(matrix(fit, variant, protocol['history_k'], True),
                              selection[variant]['settings'], protocol['fixed_xgboost_parameters'])
        model_path = ARTIFACTS / f'{variant}.ubj'
        booster.save_model(model_path)
        dvalid = matrix(validation, variant, protocol['history_k'])
        p = booster.predict(dvalid).astype(float)
        reloaded = xgb.Booster(model_file=model_path)
        error = float(np.max(np.abs(p - reloaded.predict(dvalid))))
        if error != 0:
            raise AssertionError('Model round-trip changed its predictions')
        serialization_errors[variant] = error
        if variant != 'X0':
            p = apply_fallback(p, validation, predictions['X0'])
        predictions[variant] = p
    y = validation.research_y.to_numpy()
    scores = {key: score(y, p) for key, p in predictions.items()}
    pairs = [('X2', 'X1'), ('X2', 'C1'), ('X2', 'X0'), ('X1', 'X0'), ('X0', 'B'), ('X2', 'A')]
    comparisons = {f'{new}_minus_{ref}': paired_game_bootstrap(
        y, predictions[new], predictions[ref], validation.GameID.to_numpy(),
        protocol['bootstrap_replicates'], protocol['bootstrap_seed']) for new, ref in pairs}
    saved_columns = KEYS + ['research_date', 'research_player_id', 'research_split', 'cp', 'cpoe',
                            'research_y', 'research_prior_n', 'research_prior_games',
                            'research_prior_residual_sum', 'research_latest_history_date']
    output = validation[saved_columns].copy()
    for key, p in predictions.items():
        output[f'research_{key}_probability'] = p
        output[f'research_{key}_outcome_minus_prediction'] = y - p
    output.to_csv(ARTIFACTS / 'validation_predictions.csv.gz', index=False, float_format='%.17g')
    calibration = calibration_table(y, predictions, protocol['calibration_bin_edges'])
    calibration.to_csv(ARTIFACTS / 'calibration.csv', index=False)
    for path in preserved_paths:
        if preserved[str(path.relative_to(HERE))] != sha256(path):
            raise AssertionError(f'An earlier output changed: {path}')
    if sha256(protocol_path) != protocol_hash:
        raise AssertionError('Protocol changed during execution')
    result = {
        'completed_at_utc': datetime.now(timezone.utc).isoformat(), 'settings_locked_at_utc': selection_time,
        'protocol_sha256': protocol_hash, 'verified_export_sha256': export_hashes,
        'preserved_previous_output_sha256': preserved,
        'source_sha256': {name: sha256(HERE / name) for name in ['run_xgboost.py', 'xgboost_models.py',
                          'xgboost_reporting.py', 'modeling_data.py', 'modeling_models.py', 'modeling_evaluation.py',
                          'test_xgboost.py', 'requirements.txt', 'research_python.sh']},
        'versions': {'python': platform.python_version(), **{name: version(name) for name in
                     ['numpy', 'pandas', 'scipy', 'matplotlib', 'xgboost', 'optuna', 'scikit-learn']}},
        'data': audit, 'test_predictions_produced': False, 'test_metrics_produced': False,
        'history_season': 2026, 'selection': selection,
        'inner_folds': [{'training_throws': len(train), 'training_games': int(train.GameID.nunique()),
                         'train_last_date': train.research_date.max(), 'assessment_throws': len(assess),
                         'assessment_games': int(assess.GameID.nunique()),
                         'assessment_first_date': assess.research_date.min(),
                         'assessment_last_date': assess.research_date.max()} for train, assess in folds],
        'validation_no_history_throws': int(no_history(validation).sum()),
        'serialization_max_probability_error': serialization_errors,
        'validation_scores': scores, 'comparisons': comparisons,
        'lowest_validation_log_loss_model': min(scores, key=lambda key: scores[key]['log_loss']),
        'interpretation': protocol['interpretation'],
        'original_xcp_training_excluded_2026': protocol['original_xcp_training_excluded_2026'],
    }
    (HERE / 'xgboost_results.json').write_text(json.dumps(result, indent=2) + '\n')
    write_report(result, HERE / 'xgboost_results.md')
    plot_results(result, calibration, ARTIFACTS)
    print(json.dumps({'validation_log_loss': {k: s['log_loss'] for k, s in scores.items()},
                      'lowest': result['lowest_validation_log_loss_model'], 'test_scored': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()

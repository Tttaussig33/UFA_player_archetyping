"""Bounded chronological tuning of XGBoost adjustments to saved xCP."""
from __future__ import annotations

import numpy as np
import optuna
import pandas as pd
import xgboost as xgb

from modeling_data import build_history
from modeling_evaluation import losses
from modeling_models import history_feature, log_odds

FEATURES = {
    'X0': ['research_logit_xcp'],
    'X1': ['research_logit_xcp', 'research_log1p_prior_attempts', 'research_log1p_prior_games'],
    'X2': ['research_logit_xcp', 'research_log1p_prior_attempts', 'research_log1p_prior_games',
           'research_shrunk_prior_performance_pp'],
}


def development_history(eligible, validation_end='2026-07-05'):
    """Remove reserved rows before history construction or model operations."""
    rows = eligible.loc[eligible.research_split.isin(['fit', 'validation'])].copy()
    if not rows.research_date.le(validation_end).all() or not rows.Year.astype(str).eq('2026').all():
        raise ValueError('Development data must contain only the declared 2026 dates')
    return build_history(rows).reset_index(drop=True)


def make_features(frame, variant, k):
    """An explicit whitelist excludes outcomes, IDs, locations and current-game totals."""
    if variant not in FEATURES:
        raise ValueError(f'Unknown variant: {variant}')
    result = pd.DataFrame({'research_logit_xcp': log_odds(frame.cp)}, index=frame.index)
    if variant != 'X0':
        n = frame.research_prior_n.to_numpy(float)
        games = frame.research_prior_games.to_numpy(float)
        if np.any(n < 0) or np.any(games < 0):
            raise ValueError('Negative history counts')
        result['research_log1p_prior_attempts'] = np.log1p(n)
        result['research_log1p_prior_games'] = np.log1p(games)
        if variant == 'X2':
            result['research_shrunk_prior_performance_pp'] = 100 * history_feature(frame, k)
    if not np.isfinite(result.to_numpy()).all():
        raise ValueError('Nonfinite model features')
    return result[FEATURES[variant]]


def matrix(frame, variant, k, training=False, nthread=4):
    return xgb.DMatrix(make_features(frame, variant, k),
                       label=frame.research_y.to_numpy() if training else None,
                       base_margin=log_odds(frame.cp), nthread=nthread)


def no_history(frame):
    return (frame.research_prior_n.eq(0) | frame.research_player_id.eq('')).to_numpy()


def apply_fallback(probabilities, frame, fallback):
    p = np.asarray(probabilities, dtype=float).copy()
    baseline = np.asarray(fallback, dtype=float)
    if p.shape != (len(frame),) or baseline.shape != p.shape:
        raise ValueError('Fallback predictions are not aligned with the throws')
    mask = no_history(frame)
    p[mask] = baseline[mask]
    return p


def chronological_folds(fit, specifications):
    if not fit.research_split.eq('fit').all():
        raise ValueError('Only fitting-period rows may enter tuning')
    result, assessed = [], set()
    for spec in specifications:
        if spec['train_end'] >= spec['assessment_start']:
            raise ValueError('Training must end before assessment starts')
        train = fit.loc[fit.research_date.le(spec['train_end'])].copy()
        assess = fit.loc[fit.research_date.between(spec['assessment_start'], spec['assessment_end'])].copy()
        if train.empty or assess.empty or train.research_date.max() >= assess.research_date.min():
            raise ValueError('Invalid chronological fold')
        if set(train.GameID) & set(assess.GameID):
            raise ValueError('A game crosses a fold boundary')
        keys = set(zip(assess.GameID, assess.throw_sig_id))
        if keys & assessed:
            raise ValueError('Inner assessment blocks overlap')
        assessed.update(keys)
        result.append((train, assess))
    return result


def suggest_settings(trial, search):
    r = search['ranges']
    return {
        'max_depth': trial.suggest_int('max_depth', *r['max_depth']),
        'eta': trial.suggest_float('eta', *r['eta'], log=True),
        'min_child_weight': trial.suggest_categorical('min_child_weight', r['min_child_weight']),
        'lambda': trial.suggest_float('lambda', *r['lambda'], log=True),
        'subsample': trial.suggest_float('subsample', *r['subsample']),
        'num_boost_round': trial.suggest_categorical('num_boost_round', r['num_boost_round']),
    }


def fit_booster(data, settings, fixed):
    parameters = {**fixed, **{key: value for key, value in settings.items() if key != 'num_boost_round'}}
    return xgb.train(parameters, data, num_boost_round=int(settings['num_boost_round']))


def tune_variant(variant, folds, protocol, fallback_predictions=None):
    """Every trial uses only inner training and assessment rows."""
    search, k = protocol['search'], protocol['history_k']
    if variant != 'X0' and (fallback_predictions is None or len(fallback_predictions) != len(folds)):
        raise ValueError('History variants require the X0 fallback for every inner fold')
    datasets = [(matrix(train, variant, k, True), matrix(assess, variant, k), assess)
                for train, assess in folds]
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    sampler = optuna.samplers.TPESampler(seed=search['seed'], n_startup_trials=search['n_startup_trials'],
                                        multivariate=False, constant_liar=False)
    study = optuna.create_study(direction='minimize', sampler=sampler,
                                pruner=optuna.pruners.NopPruner(), study_name=f'{variant}_2026')
    study.enqueue_trial(search['first_trial'])

    def objective(trial):
        settings = suggest_settings(trial, search)
        fold_scores, total_loss, total_n = [], 0.0, 0
        for i, (dtrain, dassess, assess) in enumerate(datasets):
            booster = fit_booster(dtrain, settings, protocol['fixed_xgboost_parameters'])
            p = booster.predict(dassess).astype(float)
            if variant != 'X0':
                p = apply_fallback(p, assess, fallback_predictions[i])
            ll = losses(assess.research_y.to_numpy(), p)['log_loss']
            fold_scores.append(float(ll.mean()))
            total_loss += float(ll.sum())
            total_n += len(ll)
        trial.set_user_attr('fold_log_losses', fold_scores)
        return total_loss / total_n

    def progress(study, trial):
        done = trial.number + 1
        if done == 1 or done % 6 == 0:
            print(f'{variant}: {done}/{search["trials_per_variant"]} settings; '
                  f'best inner log loss {study.best_value:.6f}', flush=True)

    study.optimize(objective, n_trials=search['trials_per_variant'], n_jobs=1, callbacks=[progress])
    candidates = [trial for trial in study.trials if trial.value <= study.best_value + 1e-10]
    selected = min(candidates, key=lambda t: (t.params['num_boost_round'], t.params['max_depth'], t.number))
    # Refit inner-fold models at the locked settings to supply the same X0
    # fallback to both subsequent studies. No outer-validation rows enter here.
    chosen_predictions = []
    for i, (dtrain, dassess, assess) in enumerate(datasets):
        booster = fit_booster(dtrain, selected.params, protocol['fixed_xgboost_parameters'])
        p = booster.predict(dassess).astype(float)
        if variant != 'X0':
            p = apply_fallback(p, assess, fallback_predictions[i])
        chosen_predictions.append(p)
    details = {'trial': selected.number, 'settings': selected.params,
               'pooled_inner_log_loss': selected.value,
               'fold_log_losses': selected.user_attrs['fold_log_losses'],
               'completed_trials': len(study.trials), 'features': FEATURES[variant]}
    return details, chosen_predictions, study.trials_dataframe()

"""Readable results and static scientific figures for the XGBoost comparison."""
from __future__ import annotations

import os

LABELS = {'A': 'Original xCP', 'B': 'Logistic recalibration', 'C1': 'C1: simple history model',
          'X0': 'XGBoost: xCP only', 'X1': 'XGBoost: xCP + history length',
          'X2': 'XGBoost: xCP + history length + performance'}


def write_report(result, destination):
    scores = result['validation_scores']
    best_xgb = min(['X0', 'X1', 'X2'], key=lambda key: scores[key]['log_loss'])
    change = scores[best_xgb]['log_loss'] - scores['C1']['log_loss']
    direction = 'lower' if change < 0 else 'higher'
    main = result['comparisons']['X2_minus_X1']['metrics']['log_loss']
    lo, hi = main['game_bootstrap_95_interval']
    uncertainty = ('The interval includes both improvement and worsening, so this comparison remains inconclusive.'
                   if lo <= 0 <= hi else
                   'The interval favors adding performance history.' if hi < 0 else
                   'The interval favors the history-length model without the performance feature.')
    lines = ['# XGBoost and Optuna development comparison', '',
             f"**{LABELS[best_xgb]} had the lowest validation log loss among the XGBoost versions.** "
             f"Its score was {abs(change):.6f} {direction} than C1's. "
             f"The lowest score across all six models came from **{LABELS[result['lowest_validation_log_loss_model']]}**.", '',
             'All models used the same **15,737 validation throws in 29 games** from June 15–July 5. '
             'The **18,158 throws in 33 final-test games remain unscored**.', '',
             '## Comparison', '',
             '- **X0:** xCP with a flexible adjustment learned by XGBoost.',
             '- **X1:** X0 inputs plus the thrower’s number of earlier attempts and games.',
             '- **X2:** X1 inputs plus the thrower’s earlier performance relative to xCP.', '',
             'Every version starts with the original xCP and learns an adjustment on the log-odds scale. '
             'History uses eligible 2026 throws from strictly earlier calendar dates. The performance summary is '
             '100 × sum(outcome − xCP) / (prior attempts + 800), carrying over C1’s k = 800. The denominator reduces '
             'the effect of small histories. X1 and X2 use X0 directly when no history is available or the thrower '
             f"is unknown; this covered {result['validation_no_history_throws']:,} validation throws.", '',
             'The outcome gives the thrower completion credit for recorded receiver drops. '
             'Original xCP and CPOE values are preserved.', '',
             '## Tuning', '',
             'Optuna tried **24 settings for each version**. All three had the same search ranges and budget. '
             'The search varied tree depth (1–3), learning rate, minimum leaf weight, regularization, row sampling '
             'and number of trees (25–400). It minimized mean log loss across three chronological assessment blocks '
             'within the fitting period. Every throw had equal weight; there was no class balancing.', '',
             '| Split | Training through | Assessment dates | Training games / throws | Assessment games / throws |',
             '|---|---|---|---:|---:|']
    for i, fold in enumerate(result['inner_folds'], 1):
        lines.append(f"| {i} | {fold['train_last_date']} | {fold['assessment_first_date']}–{fold['assessment_last_date']} | "
                     f"{fold['training_games']} / {fold['training_throws']:,} | {fold['assessment_games']} / {fold['assessment_throws']:,} |")
    lines.extend(['', 'The chosen settings were locked before fitting on all **43,791 throws in 80 fitting games** '
                  'and evaluating the existing validation period. History updated after completed dates; fitted '
                  'parameters stayed fixed. No early stopping or additional search used the outer validation scores. '
                  'That period already informed earlier project choices, including k = 800, so these are development results.', '',
                  '## Validation scores', '', 'Lower log loss and Brier score indicate better probability predictions.', '',
                  '| Model | Log loss | Brier score | Mean probability |', '|---|---:|---:|---:|'])
    for key, row in scores.items():
        lines.append(f"| {LABELS[key]} | {row['log_loss']:.6f} | {row['brier']:.6f} | {100*row['mean_prediction']:.2f}% |")
    lines.extend(['', f"Observed thrower completion-credit rate: **{100*scores['A']['completion_credit_rate']:.2f}%**.", '',
                  '## Does past performance help?', '',
                  '**X2 versus X1** asks whether performance history helps after accounting for xCP and history length. '
                  f"The log-loss difference was **{main['difference']:+.6f}**, with a 95% whole-game bootstrap interval "
                  f"of **[{lo:+.6f}, {hi:+.6f}]**. {uncertainty}", '',
                  'Differences below are first model minus second model; negative values favor the first model. '
                  'Intervals use 10,000 paired whole-game resamples, keeping all throws from each sampled game together. '
                  'They are conditional on the fitted models and history path. Repeated players across games and selection '
                  'across development runs limit a confirmatory interpretation. Equal-game-weight results are in the JSON file.', '',
                  '| Comparison | Log-loss difference | 95% game-bootstrap interval |', '|---|---:|---:|'])
    for key, comparison in result['comparisons'].items():
        row = comparison['metrics']['log_loss']
        low, high = row['game_bootstrap_95_interval']
        lines.append(f"| {key.replace('_minus_', ' − ')} | {row['difference']:+.6f} | [{low:+.6f}, {high:+.6f}] |")
    lines.extend(['', '## Calibration', '',
                  'Calibration checks whether probabilities match observed rates. An intercept near 0 and slope near 1 '
                  'are ideal. These are descriptive checks; they were not used to adjust the validation predictions.', '',
                  '| Model | Calibration intercept | Calibration slope |', '|---|---:|---:|'])
    for key, row in scores.items():
        lines.append(f"| {key} | {row['calibration_intercept']:.3f} | {row['calibration_slope']:.3f} |")
    lines.extend(['', 'Per-bin predicted and observed rates with throw counts are saved in '
                  '[calibration.csv](artifacts/xgboost/calibration.csv) and [calibration.png](artifacts/xgboost/calibration.png). '
                  'The uncertainty figure is [log_loss_comparisons.png](artifacts/xgboost/log_loss_comparisons.png).', '',
                  '## Selected settings', '',
                  '| Model | Depth | Trees | Learning rate | Minimum leaf weight | L2 penalty | Row fraction | Inner log loss |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|'])
    for key, selected in result['selection'].items():
        p = selected['settings']
        lines.append(f"| {key} | {p['max_depth']} | {p['num_boost_round']} | {p['eta']:.4f} | "
                     f"{p['min_child_weight']} | {p['lambda']:.2f} | {p['subsample']:.3f} | {selected['pooled_inner_log_loss']:.6f} |")
    lines.extend(['', 'This bounded search evaluates shallow XGBoost corrections using these particular history features. '
                  'Other settings or features could behave differently. Excluding 2026 from original xCP training remains '
                  'an unverified working assumption. Older seasons were excluded from this run.', '',
                  'Earlier result files were preserved and verified by file hash. New probabilities and outcome-minus-prediction '
                  'values use separate `research_X0_`, `research_X1_` and `research_X2_` columns. Saved models, locked settings, '
                  'trial records and validation predictions are under `artifacts/xgboost/`.', '',
                  'Before final test scoring, settle the model comparison and remaining development controls. '
                  'The final analysis still needs the planned frozen-history and cross-game dependence checks.', '',
                  'Implementation references: [XGBoost starting predictions](https://xgboost.readthedocs.io/en/stable/tutorials/intercept.html), '
                  '[XGBoost parameters](https://xgboost.readthedocs.io/en/stable/parameter.html), '
                  '[Optuna search](https://optuna.readthedocs.io/en/stable/reference/samplers/generated/optuna.samplers.TPESampler.html).', ''])
    destination.write_text('\n'.join(lines))


def plot_results(result, calibration, folder):
    cache = folder / 'matplotlib-cache'
    cache.mkdir(exist_ok=True)
    os.environ.setdefault('MPLCONFIGDIR', str(cache))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    labels = ['Add past performance (X2 − X1)', 'Full XGBoost vs C1 (X2 − C1)',
              'Full XGBoost vs xCP-only (X2 − X0)', 'Add history length (X1 − X0)',
              'Flexible vs logistic recalibration (X0 − B)', 'Full XGBoost vs original xCP (X2 − A)']
    fig, ax = plt.subplots(figsize=(10.5, 5.7), constrained_layout=True)
    for index, comparison in enumerate(result['comparisons'].values()):
        row = comparison['metrics']['log_loss']
        low, high = row['game_bootstrap_95_interval']
        y = len(labels) - index - 1
        ax.hlines(y, low, high, color='#17669b', linewidth=2)
        ax.plot(row['difference'], y, 'o', color='#17669b', markersize=6)
    ax.set_yticks(range(len(labels)), labels[::-1])
    ax.axvline(0, color='#777777', linestyle='--', linewidth=1)
    ax.set_xlabel('Difference in validation log loss\nNegative favors the first model in each comparison')
    ax.set_title('XGBoost development comparison\n95% paired whole-game bootstrap intervals • 29 validation games', pad=16)
    ax.grid(axis='x', alpha=.2)
    fig.savefig(folder / 'log_loss_comparisons.png', dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(2, 3, figsize=(12, 7.5), constrained_layout=True,
                             gridspec_kw={'height_ratios': [1.3, 1]})
    reference = calibration.loc[calibration.model.eq('C1')]
    for column, key in enumerate(['X0', 'X1', 'X2']):
        ax, counts_ax = axes[:, column]
        rows = calibration.loc[calibration.model.eq(key)]
        ax.plot([0, 1], [0, 1], '--', color='#aaaaaa', linewidth=1, label='Ideal')
        ax.plot(reference.mean_prediction, reference.observed_rate, 'o--', color='#6c757d',
                linewidth=1, markersize=3, label='C1')
        ax.plot(rows.mean_prediction, rows.observed_rate, 'o-', color='#17669b', markersize=4, label=key)
        ax.set_title({'X0': 'X0: xCP only', 'X1': 'X1: add history length', 'X2': 'X2: add past performance'}[key])
        ax.set_xlabel('Mean predicted probability')
        ax.set_xlim(0, 1.04); ax.set_ylim(0, 1.04)
        ax.grid(alpha=.15)
        ax.legend(loc='lower right', fontsize=8)
        bin_labels = [f'{100*r.lower:g}–{100*r.upper:g}' for r in rows.itertuples()]
        bars = counts_ax.bar(range(len(rows)), rows.n, color='#7caaca')
        counts_ax.bar_label(bars, labels=[f'{n:,}' for n in rows.n], padding=3, fontsize=8)
        counts_ax.set_xticks(range(len(rows)), bin_labels, rotation=45, ha='right', fontsize=8)
        counts_ax.set_xlabel('Predicted probability bin (%)')
        counts_ax.set_ylim(0, max(rows.n) * 1.17)
        counts_ax.grid(axis='y', alpha=.15)
    axes[0, 0].set_ylabel('Observed completion-credit rate')
    axes[1, 0].set_ylabel('Throws in bin')
    fig.suptitle('Validation calibration and sample counts • 15,737 throws in 29 games', fontsize=12)
    fig.savefig(folder / 'calibration.png', dpi=180)
    plt.close(fig)

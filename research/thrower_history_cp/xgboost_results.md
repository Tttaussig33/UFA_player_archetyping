# XGBoost and Optuna development comparison

**XGBoost: xCP + history length + performance had the lowest validation log loss among the XGBoost versions.** Its score was 0.000244 lower than C1's. The lowest score across all six models came from **XGBoost: xCP + history length + performance**.

All models used the same **15,737 validation throws in 29 games** from June 15–July 5. The **18,158 throws in 33 final-test games remain unscored**.

## Comparison

- **X0:** xCP with a flexible adjustment learned by XGBoost.
- **X1:** X0 inputs plus the thrower’s number of earlier attempts and games.
- **X2:** X1 inputs plus the thrower’s earlier performance relative to xCP.

Every version starts with the original xCP and learns an adjustment on the log-odds scale. History uses eligible 2026 throws from strictly earlier calendar dates. The performance summary is 100 × sum(outcome − xCP) / (prior attempts + 800), carrying over C1’s k = 800. The denominator reduces the effect of small histories. X1 and X2 use X0 directly when no history is available or the thrower is unknown; this covered 298 validation throws.

The outcome gives the thrower completion credit for recorded receiver drops. Original xCP and CPOE values are preserved.

## Tuning

Optuna tried **24 settings for each version**. All three had the same search ranges and budget. The search varied tree depth (1–3), learning rate, minimum leaf weight, regularization, row sampling and number of trees (25–400). It minimized mean log loss across three chronological assessment blocks within the fitting period. Every throw had equal weight; there was no class balancing.

| Split | Training through | Assessment dates | Training games / throws | Assessment games / throws |
|---|---|---|---:|---:|
| 1 | 2026-05-10 | 2026-05-15–2026-05-24 | 27 / 14,669 | 16 / 8,576 |
| 2 | 2026-05-24 | 2026-05-29–2026-06-06 | 43 / 23,245 | 24 / 13,489 |
| 3 | 2026-06-06 | 2026-06-12–2026-06-14 | 67 / 36,734 | 13 / 7,057 |

The chosen settings were locked before fitting on all **43,791 throws in 80 fitting games** and evaluating the existing validation period. History updated after completed dates; fitted parameters stayed fixed. No early stopping or additional search used the outer validation scores. That period already informed earlier project choices, including k = 800, so these are development results.

## Validation scores

Lower log loss and Brier score indicate better probability predictions.

| Model | Log loss | Brier score | Mean probability |
|---|---:|---:|---:|
| Original xCP | 0.153543 | 0.039914 | 94.86% |
| Logistic recalibration | 0.153631 | 0.039898 | 94.77% |
| C1: simple history model | 0.152928 | 0.039710 | 94.80% |
| XGBoost: xCP only | 0.153272 | 0.039801 | 94.78% |
| XGBoost: xCP + history length | 0.153301 | 0.039861 | 94.90% |
| XGBoost: xCP + history length + performance | 0.152684 | 0.039653 | 94.93% |

Observed thrower completion-credit rate: **95.09%**.

## Does past performance help?

**X2 versus X1** asks whether performance history helps after accounting for xCP and history length. The log-loss difference was **-0.000618**, with a 95% whole-game bootstrap interval of **[-0.001381, -0.000034]**. The interval favors adding performance history.

Differences below are first model minus second model; negative values favor the first model. Intervals use 10,000 paired whole-game resamples, keeping all throws from each sampled game together. They are conditional on the fitted models and history path. Repeated players across games and selection across development runs limit a confirmatory interpretation. Equal-game-weight results are in the JSON file.

| Comparison | Log-loss difference | 95% game-bootstrap interval |
|---|---:|---:|
| X2 − X1 | -0.000618 | [-0.001381, -0.000034] |
| X2 − C1 | -0.000244 | [-0.000691, +0.000278] |
| X2 − X0 | -0.000588 | [-0.001267, -0.000005] |
| X1 − X0 | +0.000029 | [-0.000260, +0.000339] |
| X0 − B | -0.000359 | [-0.000700, -0.000035] |
| X2 − A | -0.000859 | [-0.001689, -0.000224] |

## Calibration

Calibration checks whether probabilities match observed rates. An intercept near 0 and slope near 1 are ideal. These are descriptive checks; they were not used to adjust the validation predictions.

| Model | Calibration intercept | Calibration slope |
|---|---:|---:|
| A | 0.053 | 1.002 |
| B | 0.024 | 1.025 |
| C1 | 0.020 | 1.024 |
| X0 | -0.005 | 1.036 |
| X1 | 0.038 | 1.005 |
| X2 | -0.041 | 1.037 |

Per-bin predicted and observed rates with throw counts are saved in [calibration.csv](artifacts/xgboost/calibration.csv) and [calibration.png](artifacts/xgboost/calibration.png). The uncertainty figure is [log_loss_comparisons.png](artifacts/xgboost/log_loss_comparisons.png).

## Selected settings

| Model | Depth | Trees | Learning rate | Minimum leaf weight | L2 penalty | Row fraction | Inner log loss |
|---|---:|---:|---:|---:|---:|---:|---:|
| X0 | 1 | 200 | 0.0177 | 10 | 8.65 | 0.871 | 0.164237 |
| X1 | 3 | 25 | 0.0104 | 100 | 92.88 | 0.893 | 0.164188 |
| X2 | 1 | 50 | 0.0702 | 5 | 6.14 | 0.819 | 0.163962 |

This bounded search evaluates shallow XGBoost corrections using these particular history features. Other settings or features could behave differently. Excluding 2026 from original xCP training remains an unverified working assumption. Older seasons were excluded from this run.

Earlier result files were preserved and verified by file hash. New probabilities and outcome-minus-prediction values use separate `research_X0_`, `research_X1_` and `research_X2_` columns. Saved models, locked settings, trial records and validation predictions are under `artifacts/xgboost/`.

Before final test scoring, settle the model comparison and remaining development controls. The final analysis still needs the planned frozen-history and cross-game dependence checks.

Implementation references: [XGBoost starting predictions](https://xgboost.readthedocs.io/en/stable/tutorials/intercept.html), [XGBoost parameters](https://xgboost.readthedocs.io/en/stable/parameter.html), [Optuna search](https://optuna.readthedocs.io/en/stable/reference/samplers/generated/optuna.samplers.TPESampler.html).

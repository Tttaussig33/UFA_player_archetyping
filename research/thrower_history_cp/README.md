# Thrower history modeling

This folder tests whether earlier thrower performance improves probabilities beyond ShownSpace xCP. The research plan specifies the comparison. The initial executable stage fits A/B/C1/C2 through validation and leaves the later test games unscored.

## Run

From the project root, use a Python 3.12 environment with `requirements.txt` installed:

```sh
.venv/bin/python -m unittest discover -s research/thrower_history_cp -p 'test_modeling.py'
.venv/bin/python research/thrower_history_cp/run_modeling.py
```

The preserved database exports must be present under `data/database-exports/2026-10-12/`. Their SHA-256 hashes and cohort counts must match the prior audit. The program does not query or write to the production database.

## Outputs

- `modeling_protocol.json`: dates, eligibility, labels, history rules, candidate settings, numerical tolerances, scoring and selection rules recorded before fitting.
- `modeling_results.md`: readable first-run results and remaining work.
- `modeling_results.json`: scores, paired game-bootstrap comparisons, fitted coefficients, convergence checks, code/input hashes, and package versions.
- `validation_selection.json`: settings selected from validation, with the protocol hash.
- `artifacts/eligible_2026_throws.csv.gz`: audited cohort, split assignments, original cp/cpoe, and new history fields.
- `artifacts/validation_predictions.csv.gz`: the same validation throws with each model's probability and separately labeled outcome-minus-prediction measure.
- `artifacts/validation_calibration.csv` and `.png`: calibration summaries with sample counts.

Throw-level artifacts remain local and are excluded from Git. Running the command again replaces this stage's derived outputs; source exports and original statistics remain unchanged. No test predictions or test metrics are produced.

## Interpretation and next stage

The exclusion of 2026 from the original xCP fitting/tuning remains a working assumption. The initial run uses 2026-only history. The separate history-window comparison adds earlier seasons as an exploratory sensitivity analysis while their prediction provenance remains unresolved. Completion credit follows the confirmed xCP outcome rule.

Validation selects the history setting and model, so the reported validation differences are preliminary. Before final test scoring, settle the planned flexible xCP-only and history-length checks, then refit on fitting plus validation games. The final comparison needs the research plan's game-grouped uncertainty, cross-game sensitivity checks, and secondary analyses.

The older `audit.json` is retained as the original feasibility record. Its training-label status predates the later confirmation; the current outcome definition is in `research_plan.md` and `modeling_protocol.json`.

## Numerical implementation

C2 integrates the Bernoulli likelihood over a normal player adjustment using Gauss-Hermite quadrature. It fits the shared intercept, xCP slope and player standard deviation by marginal likelihood, checks higher quadrature orders using fitting data only, then integrates predictions over each player's earlier-game posterior. It uses three starting spread values to reduce dependence on initialization. A numerical upper bound of 5 on the log-odds standard deviation is a failure guard: a fit reaching it is rejected.

Independent checks compare the quadrature likelihood and posterior prediction with numerical integration, compare its analytical gradient with finite differences, and verify zero player variation recovers the logistic likelihood. Leakage checks cover same-game/same-date exclusion, future outcome changes, and unknown-player fallbacks.

Implementation references: [SciPy Gauss-Hermite quadrature](https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.roots_hermitenorm.html) and [SciPy optimization](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.minimize.html). The sports-method references are listed in the research plan.

## Compare history across seasons

```sh
zsh research/thrower_history_cp/research_python.sh -m unittest discover -s research/thrower_history_cp -p 'test_*.py'
.venv/bin/python research/thrower_history_cp/compare_history_windows.py
```

This comparison preserves the original model results and predictions. It uses the same 2026 fitting and validation throws, with either 2026-only or cumulative 2021-onward player history. Older throws are marked `history_only` and never become population-fitting targets in this comparison. The final test period remains unscored.

C1 selects k separately for each history window from the existing grid, with an additional comparison at the original selected k. C2 fits its population parameters once on the same 2026 fitting throws and changes only the history used to update the player posterior. Its long-history predictions receive an additional quadrature convergence check.

The protocol is recorded before fitting in `history_comparison_protocol.json`. Results go to `history_comparison_results.md` and `.json`. Per-throw predictions, history features, calibration counts and the comparison figure are saved separately under `artifacts/history_comparison/`. All original cp and cpoe values are retained.

## XGBoost and Optuna comparison

```sh
.venv/bin/python -m pip install -r research/thrower_history_cp/requirements.txt
zsh research/thrower_history_cp/research_python.sh -m unittest discover -s research/thrower_history_cp -p 'test_*.py'
zsh research/thrower_history_cp/research_python.sh research/thrower_history_cp/run_xgboost.py
```

The launcher uses the project's `.venv`. On macOS it makes the OpenMP library bundled with the pinned scikit-learn wheel available to XGBoost, avoiding a system-wide installation. On other platforms it simply launches Python.

Three versions learn adjustments starting from original xCP: X0 uses xCP alone; X1 adds prior attempt and game counts; X2 adds earlier performance relative to xCP. This run uses 2026-only history and the existing C1 shrinkage setting, k = 800. Players without history use X0. The original logistic models remain benchmarks.

Each version receives 24 Optuna trials using three forward chronological folds entirely inside the original fitting period. All settings are locked before evaluation on the existing outer validation throws. This outer period has informed earlier project choices, so results remain exploratory. No final-test predictions or scores are produced.

- `xgboost_protocol.json`: declared features, dates, search budget, ranges, outcome and evaluation rules.
- `xgboost_results.md` and `.json`: readable results, scores, calibration, whole-game uncertainty, settings, versions and provenance hashes.
- `artifacts/xgboost/`: trial records, locked settings, saved models, validation predictions, calibration counts and figures.

The XGBoost files are separate from earlier results. The runner verifies that earlier outputs remain unchanged. Re-running it replaces only the XGBoost comparison's derived outputs. New columns use `research_X0_`, `research_X1_` and `research_X2_` names; source cp and cpoe are preserved. Restoring a saved model requires supplying the original xCP log-odds as `base_margin` at prediction time, as the runner does.

## Quick repeatability check

```sh
zsh research/thrower_history_cp/research_python.sh research/thrower_history_cp/check_repeatability.py
```

This diagnostic assigns throwers to earlier above-xCP or at-or-below-xCP groups using only games through June 14. It examines their later validation outcomes and reuses C1/XGBoost with all histories frozen at June 14. It fits no new model, conducts no tuning, and leaves final-test games unscored. Whole-game and whole-player bootstrap intervals are reported separately, with an equal-player-weight model sensitivity.

Rules are in `repeatability_protocol.json`; readable findings and full statistics are in `repeatability_results.md` and `.json`. New per-throw predictions and frozen player histories are saved under `artifacts/repeatability/`. Prior result files are checked for preservation. The validation games have already informed development, so this is an exploratory check of predictive persistence rather than an independent confirmation or a causal estimate of skill.

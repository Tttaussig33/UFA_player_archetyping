# Comparing player history across seasons

**C1 — 2026 history remains the preferred development model.** Adding older seasons increased validation log loss by 0.000396 for C1 and increased it by 0.000432 for C2. The main comparison intervals below show the remaining uncertainty.

This comparison adds earlier seasons to player history while keeping the 2026 fitting and validation throws identical. The original first-run files are preserved. The 18,158 throws in the 33-game final test period remain unscored.

The older history pool contains **406,914 eligible throws from 2021–2025**. Of those, 217,179 belong to players appearing in 2026. Earlier-season history is available for **555 of 746 named 2026 throwers**.

## What changed

The 2026-only version resets history at the start of the season. The all-seasons version uses eligible earlier throws from 2021 onward, with equal weight and no recency adjustment. Both versions exclude the current game and all other games on the same date from history. Player identity uses stable IDs.

C1 refits its coefficients on the same 43,791 2026 fitting throws for each history window and selects k from the same grid. C2 uses identical population parameters fitted on those 2026 throws; older games update only the individual player posterior. C2 assumes a persistent player adjustment across the history window. This stage does not fit population parameters on older seasons.

## Validation results

All models are scored on the same 15,737 throws in 29 games from the June 15–July 5 validation period. Lower scores are better. These data are also used for model selection.

| Model | Log loss | Brier score | Mean prediction |
|---|---:|---:|---:|
| Original xCP | 0.153543 | 0.039914 | 94.86% |
| General recalibration | 0.153631 | 0.039898 | 94.77% |
| C1 — 2026 history | 0.152928 | 0.039710 | 94.80% |
| C1 — all earlier seasons | 0.153324 | 0.039846 | 94.78% |
| C2 — 2026 history | 0.153085 | 0.039770 | 94.80% |
| C2 — all earlier seasons | 0.153517 | 0.039929 | 94.80% |

C1 selected k = 800 for 2026-only history and k = 0 for all-seasons history. The lowest validation log loss among the history candidates came from **C1 — 2026 history**. Including B, the preferred development model is **C1 — 2026 history**.

A setting at the edge of the grid is the best among the tested values; it does not establish the optimum. The fitted history coefficient also changes with k.

## Direct history-window comparison

Each difference is all-seasons minus 2026-only. Negative values favor adding older seasons. Intervals come from 10,000 paired whole-game bootstrap samples with each throw weighted equally. They describe validation uncertainty conditional on fitted models and histories; model selection and repeated players across games limit a confirmatory interpretation.

| Comparison | Log-loss difference | 95% game-bootstrap interval |
|---|---:|---:|
| C1, separately selected k | +0.000396 | [-0.000382, +0.001381] |
| C1, k = 800 for both | +0.000708 | [+0.000113, +0.001288] |
| C2, same population parameters | +0.000432 | [-0.000260, +0.001166] |

## History coverage on validation throws

| History window | Named-thrower attempts with history | Median prior attempts per player-game | Throws using B fallback |
|---|---:|---:|---:|
| 2026_only | 98.12% | 61 | 298 |
| all_seasons | 99.24% | 204 | 122 |

## C1 tuning comparison

| k | 2026-only log loss | All-seasons log loss |
|---:|---:|---:|
| 0 | 0.153405 | 0.153324 |
| 10 | 0.153281 | 0.153468 |
| 25 | 0.153213 | 0.153478 |
| 50 | 0.153147 | 0.153474 |
| 100 | 0.153073 | 0.153481 |
| 200 | 0.153006 | 0.153516 |
| 400 | 0.152957 | 0.153574 |
| 800 | 0.152928 | 0.153636 |

## Limits and next steps

The original xCP model’s exclusion of 2026 remains unverified. Older saved xCP values may come from that model’s own training data. These results therefore test the usefulness of the available historical predictions under the current assumption; they do not establish that the older errors were measured on unseen throws.

This comparison is exploratory development work. Finish the planned flexible xCP-only calibration and history-length checks before settling the final test specification. Any later recency or season-specific changes must also be selected using development games. Keep the same reserved test cohort.

## Reproduction and saved outputs

Run `.venv/bin/python research/thrower_history_cp/compare_history_windows.py` from the project root. The comparison protocol, export hashes, source-code hashes, fitted coefficients, numerical checks, scores and uncertainty estimates are recorded in `history_comparison_results.json`.

Validation predictions, model-specific above-expected values, history features, calibration bins and the comparison figure are saved under the Git-ignored `artifacts/history_comparison/` folder. The original cp and cpoe values are retained. The first-run predictions reproduce within the declared numerical tolerance.

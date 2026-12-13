# Does earlier above-xCP performance carry forward?

Plain-language question: if a thrower did better than xCP expected in earlier games, should we expect them to keep doing better in later games?

This quick check fixes each player’s history at **June 14, 2026** and assesses the existing **15,737 validation throws in 29 games**, June 15–July 5. It reuses the saved models and settings. No new model was fitted or tuned, and no final-test games were predicted or scored.

Groups were assigned solely from earlier outcome-minus-original-xCP totals. All history lengths were retained. Later performance is measured on eligible attempted throws with their recorded xCP. The confirmed thrower completion-credit definition is unchanged.

| Earlier group | Players appearing later | Later throws | Earlier performance above xCP | Later performance above xCP |
|---|---:|---:|---:|---:|
| Above xCP through June 14 | 270 | 9,116 | +1.81 pp | +0.67 pp |
| At or below xCP through June 14 | 232 | 6,115 | -2.67 pp | -0.45 pp |
| No eligible earlier history / unknown | 38 | 506 | — | +0.56 pp |

Each rate weights throws equally. The earlier rates use the fitting-period throws of the players who appeared in validation. Players with longer histories therefore contribute more to those earlier rates. The reported early-to-later changes are descriptive; their ratio does not estimate the percentage of skill that persists.

| Later comparison: earlier above group minus at-or-below group | Difference | 95% interval resampling games | 95% interval resampling players |
|---|---:|---:|---:|
| Outcome minus original_xCP | +1.12 pp | [-0.03, +2.38] | [+0.38, +1.85] |
| Outcome minus X0 | +1.13 pp | [-0.01, +2.38] | [+0.40, +1.87] |

X0 is the existing flexible xCP-only recalibration. Its contrast checks whether the result also appears after adjusting the common xCP curve. Both kinds of interval use 10,000 resamples and fixed earlier group assignments. Game and player intervals are separate sensitivity checks.

## Do the saved models still benefit from fixed earlier history?

All model history features are frozen at June 14 throughout validation. A and B use no history; X0 is the xCP-only XGBoost model; X1 adds history length; X2 adds performance history. C1 is the earlier simple history model. Lower log loss and Brier score are better.

| Model | Log loss | Brier score |
|---|---:|---:|
| A | 0.153543 | 0.039914 |
| B | 0.153631 | 0.039898 |
| C1_frozen | 0.152838 | 0.039681 |
| X0 | 0.153272 | 0.039801 |
| X1_frozen | 0.153284 | 0.039855 |
| X2_frozen | 0.152589 | 0.039613 |

| Comparison (first minus second) | Log-loss difference | 95% interval resampling games | 95% interval resampling players |
|---|---:|---:|---:|
| C1_frozen − B | -0.000794 | [-0.001929, +0.000128] | [-0.001500, -0.000126] |
| X2_frozen − X1_frozen | -0.000695 | [-0.001420, -0.000078] | [-0.001175, -0.000221] |
| X2_frozen − X0 | -0.000683 | [-0.001319, -0.000098] | [-0.001148, -0.000218] |
| X2_frozen − C1_frozen | -0.000248 | [-0.000690, +0.000236] | [-0.000635, +0.000159] |

The primary scores weight every throw equally, so high-volume players contribute more. As an exploratory weighting sensitivity, averaging the loss difference within each player cluster and then giving clusters equal weight produced an X2-minus-X1 difference of **+0.000054**, with a player-bootstrap interval of **[-0.000698, +0.000752]**. This check shows no clear gain for the equally weighted player average. Unknown-thrower rows form separate clusters by game and use identical fallback probabilities. The result limits how strongly the aggregate improvement supports individual-player forecasting.

## What this establishes

This is an exploratory check on the same validation games already used in development. Any improvement measures predictive information in earlier performance. Team roles, throw selection, unrecorded context and sampling noise can contribute. Separately resampling games and players does not jointly account for both dependence structures. Original xCP training exclusion of 2026 remains unverified.

A practical use would be estimating how much confidence to place in a thrower’s previous CPOE when projecting their performance on a specified set of throws. A useful individual projection would need further validation of its accuracy and uncertainty. The present group comparison does not provide reliable rankings or coaching decisions by itself.

Original probabilities, CPOE and earlier result files were preserved. New per-throw outputs and the player-group assignments are under `artifacts/repeatability/`.

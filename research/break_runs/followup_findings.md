# UFA Break Runs and Substitution Decisions

Teddy Taussig | Research follow-up | December 7, 2026

## Executive Summary

The 250-to-252 discrepancy comes from the timeout filter changing which points qualify at each stage. The original rows are separate samples. A new linked cohort follows the same eligible runs forward and gives 237 second breaks in 643 chances, followed by 200 chances for a third break. [1]

Across the audited 2021-2026 data, there is evidence that substitution choices and next-point outcomes are related. Replacing all seven players is associated with a 7.5 percentage-point lower hold probability than making no changes after adjustment (95% interval -12.4 to -2.7; adjusted p = 0.007). Coach selection, wind and player quality still prevent a causal recommendation. [1]

For 2026, only the increase from the first-break rate to the second-break rate is significant after multiple-testing correction. The one clear adjacent-year change is the first-break rate rising from 21.5% in 2022 to 26.3% in 2023. Heavier points are associated with more substitutions. Returning original players is common, but its adjusted outcome advantage remains uncertain. [1]

## Why 250 became 252

| Reconciliation of the original 2026 rows | Points |
| --- | --- |
| Second breaks counted in the earlier row | 250 |
| Lose the next comparison because of a timeout | -23 |
| Lose an adjacent scored comparison at a boundary or gap | -18 |
| Enter after an older timeout falls outside the two-point filter | +43 |
| Eligible chances in the next row | 252 |

The arithmetic is 250 - 41 + 43 = 252. All 43 additions have a timeout on the first broken point, followed by two points without a recorded timeout. Their second break was excluded, but the next opportunity passed the rolling filter. This makes the earlier display misleading if read as a funnel. [1]

A break is a goal by the team that started the point on defense. A hold is a goal by the team that received the pull. Each chance below is one observed scored point, with an identifiable position in a run.

## Only the first increase is clear in 2026

The linked sample starts with eligible first-break opportunities and keeps later points only when their preceding break is also eligible in that same run. A timeout or missing comparison ends follow-up for that run. Quarter starts and holds reset the run. [1]

![2026 linked cohort, 127 audited games. Labels show breaks/chances. Bars are pointwise 95% whole-game bootstrap intervals. Source [1].](artifacts/followup_figures/stage_rates.png)

| Stage | Breaks / chances | Break rate | 95% interval |
| --- | --- | --- | --- |
| 0 to 1 | 822 / 3053 | 26.9% | 25.2% to 28.7% |
| 1 to 2 | 237 / 643 | 36.9% | 33.0% to 41.0% |
| 2 to 3 | 78 / 200 | 39.0% | 31.4% to 46.7% |
| 3 to 4 | 33 / 65 | 50.8% | 39.1% to 62.1% |

| Compared with preceding stage | Change in rate | Adjusted p | Significant |
| --- | --- | --- | --- |
| 1 to 2 versus 0 to 1 | +9.9 pp | <0.0001 | Yes |
| 2 to 3 versus 1 to 2 | +2.1 pp | 0.618 | No |
| 3 to 4 versus 2 to 3 | +11.8 pp | 0.181 | No |

The second-break rate is 9.9 percentage points higher than the first-break rate (95% difference interval +5.7 to +14.5). The later increases are imprecise; the fourth-break rate has only 65 chances. All three tests account for related points within a game and use Holm correction. A nonsignificant result does not establish equal rates.

Keeping the original rolling filter gives 36.9%, 36.9% and 40.4% for the second, third and fourth breaks; it reaches the same significance conclusion. Including timeout-affected points also reaches that conclusion. The fourth-break estimate changes with eligibility, so its exact size is sensitive to the filter.

These are comparisons of observed run stages. They do not isolate momentum. A Miller-Sanjurjo-adjusted momentum analysis, with direction and lineup effects addressed, remains a separate step.

## The clearest year change is from 2022 to 2023

Using the same linked rules each year, the first-break rate rose by 4.8 percentage points from 2022 to 2023 (95% interval +2.7 to +7.0; Holm-adjusted p = 0.00026). No other adjacent-year comparison survives correction across all 20 tests. [1]

![Audited regular-season games, linked cohort. All panels share the same percentage scale. Bars show pointwise 95% intervals. Source [1].](artifacts/followup_figures/year_rates.png)

| Year | First break | Second break | Third break | Fourth break |
| --- | --- | --- | --- | --- |
| 2021 | 22.1% 731/3301 | 26.6% 158/593 | 34.6% 46/133 | 43.6% 17/39 |
| 2022 | 21.5% 860/4000 | 27.9% 196/703 | 29.3% 49/167 | 40.5% 17/42 |
| 2023 | 26.3% 888/3373 | 31.0% 220/709 | 34.5% 57/165 | 39.5% 17/43 |
| 2024 | 26.8% 887/3314 | 30.3% 219/722 | 35.1% 61/174 | 32.7% 16/49 |
| 2025 | 25.2% 785/3113 | 35.3% 225/637 | 40.9% 74/181 | 53.3% 32/60 |
| 2026 | 26.9% 822/3053 | 36.9% 237/643 | 39.0% 78/200 | 50.8% 33/65 |

Each cell gives the rate and breaks/chances. An overall six-year test also detects variation in the first-break rate (adjusted p < 0.0001) and second-break rate (p = 0.003). This does not imply that a particular adjacent pair differs at the second stage.

Restricting both opponents to 17 team IDs present every year keeps the 2022-to-2023 first-break change significant (+5.4 points; adjusted p = 0.021). The overall second-break year effect disappears in that sensitivity (p = 1.000). Team composition and reduced sample size both affect that comparison.

These estimates describe the audited sample, with exclusions listed in Coverage and methods. Schedule, roster, venue and rule differences have not been identified as causes of the year change.

## A full change can bring the original line back

For the receiving team in 2026, the requested groups are 0, 1-3, 4-6 and 7 players changed. The following table preserves the original rolling timeout filter and compares the previous closing seven with the next starting seven. [1]

| Players changed | After one break points (% of 674) | After two breaks points (% of 250) |
| --- | --- | --- |
| 0 | 66 (9.8%) | 2 (0.8%) |
| 1-3 | 145 (21.5%) | 19 (7.6%) |
| 4-6 | 171 (25.4%) | 86 (34.4%) |
| 7 | 292 (43.3%) | 143 (57.2%) |

The 674 and 250 denominators are observed next points with known lineups. Four of 678 chances after one break and two of 252 after two breaks have unknown lineups. A 1-3-player change may include defensive crossovers; the count alone does not establish player roles. A 4-6-player change likewise does not identify who the key players are.

## Compare the next seven with both earlier lineups

A = starters on the first broken point; B = starters on the second broken point; C = starters on the next point. The two columns below compare C with A and C with B. Both use opening lineups and the same 250 known cases. [1]

| Players different | From original seven A | From previous seven B |
| --- | --- | --- |
| 0 | 74 (29.6%) | 2 (0.8%) |
| 1-3 | 87 (34.8%) | 19 (7.6%) |
| 4-6 | 39 (15.6%) | 87 (34.8%) |
| 7 | 50 (20.0%) | 142 (56.8%) |

In 74/250 cases (29.6%), the next point starts with exactly the original seven. In 142/250 (56.8%), all seven differ from the previous starters. These statements can both be true: A plays, B replaces A, then A returns.

The 142 differs from the 143 in the first table because the first table uses the previous closing lineup, while this comparison uses its starting lineup. Recorded within-point substitutions can change those identities.

For the stricter check that original players actually sat the intervening point, exclude timeouts and injury markers on the first two points. Among 184 eligible cases, at least one original player returned after sitting in 149 (81.0%). All seven original players sat and returned in 44 (23.9%). These are counts of points, not counts of individual players. Raw lineup records have not been checked against video.

## Possessions add useful workload information

Workload includes throws and possessions by both teams during the preceding point. On a broken point, resolved possession totals are even: 2 means one possession for each team; 4 means two each; 6 or more means at least three each. These are exposure proxies, not direct measurements of fatigue. [1]

| Previous-point possessions | Known lineups | Average players changed | All seven changed |
| --- | --- | --- | --- |
| 2 | 935 | 5.04 | 435/935 (46.5%) |
| 4 | 101 | 6.10 | 61/101 (60.4%) |
| 6 or more | 32 | 5.94 | 22/32 (68.8%) |

Across 1,068 known-lineup points after at least one break in 2026, more possessions are associated with more changes (rank correlation 0.136; 95% interval 0.077 to 0.188). The corresponding association is stronger for throws (0.301; interval 0.235 to 0.367). Both adjusted p-values are 0.0015 in the exploratory whole-game bootstrap tests.

## Throws and possessions describe different demands

| Previous-point workload | Known lineups | Average changed | All seven changed |
| --- | --- | --- | --- |
| 0-20 throws / 2 possessions | 817 | 4.91 | 43.8% |
| 0-20 throws / 4+ possessions | 54 | 6.06 | 63.0% |
| 21+ throws / 2 possessions | 118 | 5.97 | 65.3% |
| 21+ throws / 4+ possessions | 79 | 6.06 | 62.0% |

Teams changed about 4.91 players after points with at most 20 throws and two possessions, versus 6.06 after points with over 20 throws and at least four possessions. The four-cell comparison keeps the two workload measures visible instead of choosing an unsupported numerical weight for each.

Clock duration also correlates with substitutions (0.279; interval 0.206 to 0.355; adjusted p = 0.0015), but only 659 known-lineup cases have a consistent duration in both event streams. Missing duration limits that comparison.

The cutoff of 20 throws and the possession bands organize the descriptive analysis; they are not validated fatigue thresholds. These workload summaries include all observed run lengths, whereas the significance tests for extending a run stop at the fourth break.

## Full line changes are associated with fewer next point holds

The outcome comparison includes 5,871 scored next points after one or two breaks across 819 games in 2021-2026. Prior break history must be free of recorded timeouts and the relevant lineups must be known. Current-point timeouts remain included because they occur after the starting-line decision. A hold means the receiving team scores and stops the break run. [1]

| Players changed | Next points held / observed | Unadjusted hold rate |
| --- | --- | --- |
| 0 | 435/648 | 67.1% |
| 1-3 | 1095/1578 | 69.4% |
| 4-6 | 934/1448 | 64.5% |
| 7 | 1289/2197 | 58.7% |

![Adjusted associations, 2021-2026. Bars are pointwise 95% game-clustered intervals. Reference is 0 changes. Source [1].](artifacts/followup_figures/outcome_associations.png)

| Change group versus 0 | Adjusted difference | Adjusted p |
| --- | --- | --- |
| 1-3 | +0.0 pp | 0.999 |
| 4-6 | -3.7 pp | 0.266 |
| 7 | -7.5 pp | 0.007 |

Adjustment includes the receiving team, opponent, season, quarter, score margin, game clock, prior run stage, throws and possessions. Full changes remain associated with a lower hold probability when injury-affected pairs are excluded (-8.8 points; adjusted p = 0.002) and with the rolling timeout filter (-7.0; p = 0.021). In 2026 alone, that estimate is less precise and not significant (-11.4; p = 0.315).

There is no clear evidence that the substitution association differs after the combined high-workload condition (joint interaction p = 0.956). That test has wide uncertainty, particularly for keeping all seven after heavy points.

For 1,045 eligible points after two breaks, returning at least one original player is associated with +9.9 points in hold probability (95% interval +1.7 to +18.0). Its p-value rises from 0.018 to 0.072 after correcting four comparisons, so this is a suggestive result to investigate. Coaches may choose changes because of fatigue, matchup or weak play; these associations do not establish which choice would improve the same situation.

## Does wind help explain repeat breaks?

Across 597 outdoor games covering all 27 teams, defenses broke again on 38.9% of chances in strong wind along the field (65/167) and 31.2% in calm weather (338/1,082). After accounting for teams, venue and game situation, the difference was inconclusive (+5.2 percentage points, p = 0.27). We still need each team’s attacking end to identify upwind breaks.

[Weather data and field orientations](wind/README.md)

[Wind and second breaks for all teams](wind/team_wind_summary.csv)

## Coverage and methods

The source audit retained 821 regular-season games and 32,392 scored points. Event streams must agree with the recorded final score and with each other on the point context. Unknown run histories stay unknown after a gap until a hold resets the sequence. End-of-period possessions without a goal are censored. [2, 3]

| Season | Scheduled final games | Missing logs | Score mismatches | Audited games |
| --- | --- | --- | --- | --- |
| 2021 | 127 | 0 | 0 | 127 |
| 2022 | 150 | 0 | 2 | 148 |
| 2023 | 144 | 0 | 0 | 144 |
| 2024 | 144 | 0 | 3 | 141 |
| 2025 | 144 | 0 | 10 | 134 |
| 2026 | 132 | 1 | 4 | 127 |

The historical export contains 759 games, including games outside the regular-season target. All exported game and event totals reconcile to the database inventory and there are no duplicate event positions. The analysis then applies the regular-season and score checks above. Historical sources are live database exports; 2026 uses the larger preserved raw-event collection. [2, 3]

## Three samples answer different questions

Original rolling sample: a point qualifies when neither it nor its immediate predecessor has a recorded timeout. Run stage is assigned before filtering. This preserves the earlier descriptive lineup comparison and allows later stages to re-enter after a timeout.

Linked sample: a later stage also requires its immediately preceding break to belong to the linked cohort. It prevents re-entry within a run and supports a nested display. Eligibility still depends on recorded timeouts, so this is a selected sample of opportunities.

Outcome sample: after one or two breaks, require known lineups and timeout-free prior break history. Include current-point timeouts to avoid excluding a consequence of the decision or next-point play. There are 670 such current-timeout points among the 5,871 outcomes. The outcome and linked tables therefore have different denominators by design.

## How significance was assessed

Stage tests use game-clustered ratio covariance and two-sided t tests, with 10,000 whole-game bootstrap draws for confidence intervals. All three adjacent-stage comparisons form one Holm family. Year tests use independent annual game clusters and Welch-Satterthwaite degrees of freedom; all 20 adjacent-year contrasts form one family. Four omnibus year tests form another.

Workload tests recompute Spearman correlations in 2,000 whole-game resamples and use centered, two-sided approximate bootstrap tests; the three workload comparisons receive Holm correction. The reported p = 0.0015 is the adjusted simulation-resolution floor, not a more precisely estimated tail probability.

Outcome models are linear probability regressions with game-clustered CR1 covariance and t intervals. Three substitution contrasts are corrected together; the return model corrects four coefficients together. Three workload interaction contrasts form their own family. All confidence intervals shown are pointwise, not multiplicity-adjusted. The analyses and sensitivity models are exploratory.

## Interpretation and reproducibility

Game clustering handles related points within a game. It does not additionally model dependence between games played by the same franchise or across seasons. The stable-team check uses recorded team IDs; it does not prove constant rosters, venues or franchise identity.

The main outcome model has full column rank. Six of its 5,871 fitted probabilities exceed 1, a known limitation of linear probability models. They were not clipped or used as individual forecasts. The 2026-only model has 14 such predictions among 1,001 points. A logistic model is a useful follow-up for model-form sensitivity before using individual predictions.

The strict returning-player comparison has only 26 no-change cases across all seasons. Its interval and corrected p-value should guide interpretation. Counts of replacements do not prove O-line or D-line roles, and opening-line records alone cannot establish that someone sat a whole point when substitution markers intervene.

The next comparison asks whether substitution choices still predict holds among teams facing similar opponents, workloads and wind conditions. The current outcome model excludes wind, attacking direction, individual player ability and cumulative minutes. Coaches selected the lineups. A momentum claim also requires an appropriate streak-bias correction and null model.

## Sources and saved calculations

[1] Derived results: followup_results.json; definitions: followup_protocol.json; point construction: followup_data.py; inference: followup_stats.py. All are in research/break_runs. The initial protocol preceded the new inference; precise implementation details are also recorded with the results.

[2] Historical source: prod.game_events_raw, read-only export on December 7, 2026. The saved query is historical_export.sql. historical_source_receipt.json records counts and SHA-256 hashes. Normalized per-game JSON and the compressed export are preserved in artifacts/historical_raw.

[3] Schedule and team records: data/database-exports/2026-10-12/games.csv and teams.csv. Preserved 2026 event logs: research/dead_disc_study/raw_events. Score and point exclusions are listed in followup_audit.json. The original pilot and earlier descriptive result files remain available separately.

[4] Verification: check_followup.py independently reconstructs run stages from both raw event streams, checks source lineup identities, throw counts and possession identities, and compares unchanged 2026 fields with the earlier extract. followup_verification.json records the results and hashes. All 20 parser, cohort and inference regression tests passed.

[5] Method references: Statsmodels documentation for cov_cluster and multipletests, and SciPy documentation for spearmanr. The calculations use NumPy and SciPy implementations in the saved script; Statsmodels was consulted as a reference, not used as the installed analysis package.

[Game-cluster covariance reference](https://www.statsmodels.org/stable/generated/statsmodels.stats.sandwich_covariance.cov_cluster.html)

[Holm multiple-testing reference](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html)

[Spearman correlation reference](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html)

Reproduce from the repository root with the existing research environment: run followup_data.py, then followup_stats.py, then check_followup.py. Each script lives under research/break_runs. The saved raw source files are required. Generate the figures with write_followup.py --figures, then generate the document with the bundled document Python runtime.

# UFA break runs: coaching decisions after a break

December 7, 2026

After a team gets broken, who should play its next offensive point: the same seven, a few replacements, or a fresh line? The answer may depend on the situation. The immediate goal is to describe coaching choices and the outcomes that follow before fitting a model.

This is an exploratory description of 127 audited 2026 regular-season games. Of 5,059 scored points, 4,994 have a known prior break-run stage; 65 have an ambiguous history after a data gap. Excluding current and preceding points with recorded timeout markers leaves 4,127 scored points, including 1,074 following a break.

## Run stages without recorded timeouts

| Transition | Breaks / opportunities | Next-break rate | 95% game-bootstrap interval |
|---|---|---|---|
| 0 → 1 | 822/3053 | 26.9% | 25.2%–28.7% |
| 1 → 2 | 250/678 | 36.9% | 33.0%–40.9% |
| 2 → 3 | 93/252 | 36.9% | 30.0%–44.0% |
| 3 → 4 | 36/89 | 40.4% | 30.5%–50.0% |
| 4 → 5 | 15/31 | 48.4% | 30.8%–66.7% |
| 5 → 6 | 9/15 | 60.0% | 35.7%–83.3% |
| 6 → 7 | 2/7 | 28.6% | 0.0%–66.7% |
| 7 → 8 | 1/2 | 50.0% | 0.0%–100.0% |

The repeat-break rate is 36.9% after one break and 36.9% after two. Their difference is +0.03 percentage points, with a 95% whole-game bootstrap interval of -7.08 to +7.41 points. After three breaks, the estimate is 40.4%, but only 89 observations support it. Longer stages are too sparse for precise conclusions. These cohorts contain different teams, opponents and situations.

Stage zero means a quarter opener or a point immediately following a hold. Each stage counts eligible opportunities for another break, not the fraction of all completed runs that reach that length. Stages are assigned before filtering timeouts; excluded points are never joined together. Quarters and missing points interrupt eligibility. Unscored period endings are censored. Intervals use 5,000 whole-game bootstrap resamples and are exploratory, without multiplicity adjustment.

## Substitution choices and outcomes

| Prior breaks | Players changed | Times observed | Percentage of lineup choices | Broken again |
|---|---|---|---|---|
| 1 | 0 | 66 | 9.8% | 25/66 (37.9%) |
| 1 | 1-2 | 120 | 17.8% | 39/120 (32.5%) |
| 1 | 3-6 | 196 | 29.1% | 74/196 (37.8%) |
| 1 | 7 | 292 | 43.3% | 111/292 (38.0%) |
| 2 | 0 | 2 | 0.8% | 2/2 (100.0%) |
| 2 | 1-2 | 15 | 6.0% | 4/15 (26.7%) |
| 2 | 3-6 | 90 | 36.0% | 33/90 (36.7%) |
| 2 | 7 | 143 | 57.2% | 54/143 (37.8%) |

Compare the receiving team's previous closing seven with its next opening seven. Four first-break and two second-break comparisons lack a valid lineup. A complete change does not by itself establish that a coach used the designated D-line. The raw outcome rates compare selected situations and cannot establish the best substitution policy.

## Previous-point workload

| Throws by both teams | Known lineups | Mean players changed |
|---|---|---|
| 0-10 | 434 | 4.32 |
| 11-20 | 437 | 5.64 |
| 21+ | 197 | 6.01 |

Workload includes throws by both teams, resolved possessions, turnovers and recorded point duration. More total throws went with more substitutions (Spearman rho = 0.30, 1,068 known lineups). Own-team throws and opponent throws were both positively associated with changes (rho = 0.26 and 0.23). These are unadjusted associations across post-break stages.

With two-stream-consistent game-clock duration, the mean was 3.08 substitutions after points lasting at most 30 seconds (61 known lineups) and 5.90 after points over 120 seconds (83). Duration is unavailable for 411 of the 1,074 post-break points. It is a workload proxy, not a direct fatigue measure.

## Player-role proxies

A provisional role measure uses each player's starts in other games that season: at least 20 starts, with no more than 30% on receiving points, identifies a defense-leaning player. After a first break, 201/678 next lineups contained at least four such players; 94 lineups could not be classified confidently. Their 63/201 repeat-break rate (31.3%) is a descriptive proxy result, not evidence that using a D-line is superior. Exact crossover counts and sevens previously used on defense are retained separately. D1/D2 and star designations still need validation.

## Team differences

Ordinary broken rate counts how often a team was broken on scored offensive points without a timeout. Usable next-point comparisons counts the occasions after a break when we could compare the team's lineups across two consecutive scored points in the same quarter, with neither point containing a timeout. The last two percentages use that comparison count.

| Team | Ordinary broken rate | Usable next-point comparisons | Same seven | All seven changed |
|---|---|---|---|---|
| Atlanta Hustle | 35/179 (19.6%) | 28 | 0.0% | 0.0% |
| Austin Sol | 35/177 (19.8%) | 26 | 7.7% | 34.6% |
| Boston Glory | 27/159 (17.0%) | 23 | 21.7% | 47.8% |
| Carolina Flyers | 38/192 (19.8%) | 30 | 10.0% | 16.7% |
| Chicago Union | 81/203 (39.9%) | 67 | 7.5% | 49.3% |
| Colorado Apex | 106/267 (39.7%) | 84 | 6.0% | 40.5% |
| DC Breeze | 49/191 (25.7%) | 42 | 4.8% | 2.4% |
| Houston Havoc | 102/236 (43.2%) | 84 | 2.4% | 63.1% |
| Indianapolis AlleyCats | 57/212 (26.9%) | 41 | 17.1% | 34.1% |
| Madison Radicals | 55/207 (26.6%) | 45 | 2.2% | 84.4% |
| Minnesota Wind Chill | 28/170 (16.5%) | 21 | 0.0% | 90.5% |
| Montreal Royal | 53/179 (29.6%) | 41 | 12.2% | 48.8% |
| New York Empire | 26/197 (13.2%) | 22 | 4.5% | 63.6% |
| Oakland Spiders | 16/158 (10.1%) | 11 | 0.0% | 81.8% |
| Oregon Steel | 97/243 (39.9%) | 70 | 7.1% | 60.0% |
| Philadelphia Phoenix | 110/244 (45.1%) | 78 | 14.1% | 53.8% |
| Pittsburgh Thunderbirds | 120/276 (43.5%) | 100 | 13.0% | 36.0% |
| Salt Lake Shred | 48/209 (23.0%) | 33 | 3.0% | 42.4% |
| San Diego Growlers | 40/184 (21.7%) | 34 | 0.0% | 50.0% |
| Seattle Cascades | 51/207 (24.6%) | 33 | 0.0% | 12.1% |
| Toronto Rush | 51/206 (24.8%) | 39 | 7.7% | 69.2% |
| Vegas Bighorns | 150/274 (54.7%) | 116 | 4.3% | 65.5% |

Boston example: 27 breaks occurred, but only 23 had a usable next-point comparison. Two following points contained timeouts; two breaks were the last scored point of their quarter. So 27 − 2 − 2 = 23. Boston's Same seven and Change seven percentages both use 23.

Ordinary broken rates use all scored receiving points without a recorded current-point timeout. Post-break choices use the stricter current-and-previous-point timeout filter and all known run stages. These denominators differ. Season-other-game team baselines average 28.5%, 32.8%, 35.6% and 37.9% across stages 0, 1, 2 and 3 respectively: the team mix changes with run length. They are descriptive baselines, not adjusted estimates. Across 22 teams, ordinary broken rate versus unchanged-seven frequency has Pearson r = 0.18 (Spearman rho = 0.34); this small ecological comparison does not establish a policy advantage.

## Sensitivities

| Prior breaks | Inclusive breaks / opportunities | Inclusive rate |
|---|---|---|
| 0.0 | 1081/3516 | 30.7% |
| 1.0 | 372/951 | 39.1% |
| 2.0 | 126/343 | 36.7% |
| 3.0 | 46/115 | 40.0% |
| 4.0 | 22/41 | 53.7% |
| 5.0 | 11/19 | 57.9% |
| 6.0 | 2/7 | 28.6% |
| 7.0 | 1/2 | 50.0% |

Including timeout points gives 39.1% after a first break and 36.7% after a second. These do not replace the original pooled 39.6% after-any-break result: the new stage-specific denominators differ. Injury-free and pre-final-minute stage tables, team-stage choices, every exact substitution count, workload-stage tables, and role proxies are in descriptive_results.json. Excluding in-point timeouts may select on events after the lineup decision; neither cohort is a causal comparison.

## Next research steps

1. Review separate 0→1, 1→2 and later-stage percentages, exact 0–7 substitutions, crossover counts and outcomes. Start with one or two manageable factors before a larger model.
2. Extend the audited parser to older seasons and compare team-season habits. The database inventory contains 759 games from 2021–2025, but their raw logs were not successfully exported and audited in this pass. Current findings are 2026 only.
3. Match each game's actual stadium, date, start time/timezone and playing window to hourly wind speed, direction and gusts. Verify field orientation before labeling upwind/downwind. Keep independently verified calm outdoor games and indoor games distinct.
4. Verify Indianapolis venues individually. Grand Park was climate controlled, while official 2026 listings identify Kuntz Stadium. The July 11 Pittsburgh–Indianapolis run is therefore not automatically an indoor example.
5. Compare lineup choices within similar team/opponent strength, score, quarter, wind and prior-point workloads. Preserve player identities for later questions about specific dominant players. Selection into a lineup remains a limitation of observational comparisons.
6. Handle timeouts separately after validating caller, possession, timing and within-point substitutions. Later test whether recent breaks add information beyond context, using a state-consistent null and the Miller–Sanjurjo finite-sequence principle. Residual association alone does not establish psychological momentum.

## Sources and reproducibility

- Analysis: research/break_runs/descriptive_results.json, descriptive_protocol.json and descriptive_verification.json; preserved ShownSpace schedule and UFA game-event logs.
- Rules: https://watchufa.com/sites/default/files/UFA%20Rule%20Book%202026.pdf
- Weather: https://open-meteo.com/en/docs/historical-weather-api
- Indianapolis venues: https://www.watchufa.tv/indianapolis-alleycats-2 and https://watchufa.com/node/8090
- Finite-sequence bias: Miller and Sanjurjo (2018), Econometrica; https://arxiv.org/pdf/1902.01265

The independent check reconciled all 4,994 known stages to both original goal streams, 1,470 available post-break lineup comparisons to raw line markers, 4,524 previous-point throw counts, and all 5,059 timeout masks. Thirteen focused tests passed. Film, weather and historical-season validation remain pending.

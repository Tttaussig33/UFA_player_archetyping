# Factors Associated with Consecutive Breaks in Professional Ultimate Frisbee

**Teddy Taussig · Connecticut College · COM 495**

[Break rates by season](break_rates.csv) · [Substitutions and holds](substitutions.csv) · [Code and verification](../research/break_runs/README.md)

What contributes to multiple breaks in a row? This guide follows the sections and tables in the separately distributed paper. The analysis uses play-by-play records from 821 Ultimate Frisbee Association regular-season games played between 2021 and 2026.

## How a break run is counted

A team earns a *break* when it starts a point on defense and scores. It then pulls again. If it scores on that next point in the same quarter, it earns a second consecutive break. A goal by the team that started on offense is a *hold*. It ends the run.

At the start of a quarter or after a hold, the defense can earn a first break. After a break, it can earn another. A *break opportunity* occurs when the offense turns the disc over. Each point with at least one such turnover counts once in the conversion rate. A *clean hold* is a goal by the offense without a turnover.

The break-rate tables track uninterrupted runs. In 2026, teams earned 822 eligible first breaks. Of those, 87 had no linked next scored point in the quarter and 92 were followed by a point with a timeout. Teams broke again on 237 of the remaining 643 points (36.9%).

## Break rates by season

*Sections 5.1–5.2, Figure 1 and Tables 1–2*

| Season | First break | Second break |
|---|---:|---:|
| 2021 | 731 / 3,301 (22.1%) | 158 / 593 (26.6%) |
| 2022 | 860 / 4,000 (21.5%) | 196 / 703 (27.9%) |
| 2023 | 888 / 3,373 (26.3%) | 220 / 709 (31.0%) |
| 2024 | 887 / 3,314 (26.8%) | 219 / 722 (30.3%) |
| 2025 | 785 / 3,113 (25.2%) | 225 / 637 (35.3%) |
| 2026 | 822 / 3,053 (26.9%) | 237 / 643 (36.9%) |
| **All seasons** | **4,973 / 20,154 (24.7%)** | **1,255 / 4,007 (31.3%)** |

The defense scored more often after a first break in every season. Two changes contributed. The offense turned the disc over on 43.7% of points after one break, up from 38.2%. When the offense turned it over, the defense scored 71.6% of the time, up from 64.7%.

In 2023 the league moved the pull forward. On points that opened a quarter or followed a hold, the offense’s first throw was 8.6 yards farther from the end zone it attacked. The first break rate rose from 21.5% to 26.3% and stayed near that level. The data cannot isolate the rule change from other differences between seasons.

## Score, workload and wind

*Sections 5.3–5.4 and Table 3*

- The offense conceded a second break on 34.5% of points when trailing and 21.8% when tied or ahead. Comparing similar teams and game situations gave estimated rates of 31.9% and 30.7%. The raw comparison mixes the score with differences in team strength.
- The observed rate was similar after a point with two possessions (31.3%) and one with at least four (31.2%).
- In the [outdoor wind analysis](../research/break_runs/wind/README.md), defenses earned a second break on 38.9% of points in strong lengthwise wind and 31.2% in calm conditions. After adjustment the estimates were 37.5% and 32.3%. The difference was inconclusive. We lack a record of which physical end each team defended at the opening pull.

## Offensive substitutions and team depth

*Sections 4.3–4.6, 5.5–5.9 and 6.2, Tables 4–6*

The coach chooses a lineup before knowing whether a timeout will follow. We exclude timeouts from the start of the first break through the next pull and keep calls later in the next point. Of 4,721 eligible points, 3,133 in 545 games had both lineups, adequate prior team records and known wind or indoor conditions. We count changes from the players on the field when the offense conceded the first break to those who started the next point.

**Table 4** compares the model’s scoring predictions for the same mix of teams and conditions. Estimated hold rates were 69.1% with no change, 66.5% after replacing one to six players and 59.3% after replacing all seven. Both comparisons with a full change remained significant after correction for three tests. No change and a partial change were statistically indistinguishable. Estimated clean hold rates were 54.6%, 52.7% and 44.9%, respectively.

**Table 5** estimates each substitution count separately. The estimated rates for zero and seven can differ slightly between models.

| Changes after one break | Holds / points | Observed hold rate | Adjusted hold rate |
|---|---:|---:|---:|
| 0 | 287 / 421 | 68.2% | 69.5% |
| 1 | 257 / 379 | 67.8% | 68.8% |
| 2 | 235 / 339 | 69.3% | 66.8% |
| 3 | 169 / 231 | 73.2% | 70.2% |
| 4 | 120 / 189 | 63.5% | 60.9% |
| 5 | 138 / 198 | 69.7% | 69.4% |
| 6 | 180 / 294 | 61.2% | 62.4% |
| 7 | 630 / 1,082 | 58.2% | 58.9% |

Three substitutions had the highest estimate, but no pair of counts differed significantly after correcting for all 28 comparisons. The [comparison table](substitutions.csv) reports the contrasts relative to a full change.

**Table 6** shows predicted hold rates as the previous point’s workload and the offense’s depth vary together. Throws include both teams. Depth estimates how many players were available with above-average offensive production per start.

| Previous throws | Above-average players | No change | Partial | Full |
|---:|---:|---:|---:|---:|
| 8 | 3 | 63.4% | 67.1% | 55.2% |
| 8 | 7 | 72.4% | 66.6% | 59.4% |
| 18 | 3 | 65.6% | 66.4% | 57.9% |
| 18 | 7 | 74.6% | 65.9% | 62.1% |

A full change had the lowest estimate in all four examples. We did not establish a workload or level of depth at which the preferred decision changes. Only 43 of 869 points after at least 18 throws featured an unchanged lineup. A separate check of 1,976 points with matching game-clock durations found no clear change in the comparison with duration.

Effective rotation measures how evenly offensive starts were distributed. Depth counts players from the previous game who exceeded the league average for offensive contribution per start on the first possession. Ratings require at least ten starts in the preceding 365 days. Depth includes players already on the field. A separate check counts only potential substitutes.

When the defense added players with above-average offensive production, its estimated second break rate was 36.0%, compared with 37.4% when that count stayed the same. Adding those players showed no clear advantage in creating or converting break opportunities. All lineup comparisons describe associations.

## Timeout timing

The earlier rule applied the break-rate exclusions to lineup decisions as well. Among those 2,685 points, predicted hold rates were 73.3%, 69.8% and 64.1% in the same order. Only the comparison between no change and a full change was significant after correction. We chose the revised rule after inspecting these estimates because it matches what the coach knew at the pull. The findings are exploratory.

There were no explicit calls logged between a break and the next pull. We cannot infer the frequency of those calls. Before any timeout exclusions, the team that conceded the break recorded its own timeout during 2.7% of the next scored points after exactly one break (163/6,002) and 3.6% after at least two (100/2,767). The logs did not always agree on who called timeout.

## Supporting materials

[Methods and model outputs](../research/break_runs/README.md) · [Earlier class presentation](../research/break_runs/Professional_Ultimate_Frisbee_Player_Substitution_Analysis.pptx) · [Repository home](../README.md)

The presentation predates the analysis of individual substitution counts and player contribution.

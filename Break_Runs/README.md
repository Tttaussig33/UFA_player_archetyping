# Factors Associated with Consecutive Breaks in Professional Ultimate Frisbee

**Teddy Taussig · Connecticut College · COM 495**

[Break rates by season](break_rates.csv) · [Substitutions and holds](substitutions.csv) · [Code and verification](../research/break_runs/README.md)

What contributes to multiple breaks in a row? This guide follows the sections and tables in the separately distributed paper. The analysis uses play-by-play records from 821 Ultimate Frisbee Association regular-season games played between 2021 and 2026.

## How a break run is counted

A team earns a *break* when it starts a point on defense and scores. It then pulls again. If it scores on that next point in the same quarter, it earns a second consecutive break. A receiving team that scores earns a *hold*, ending the run.

The two opportunities have different denominators. In 2026, teams earned 822 first breaks. Of those, 87 had no linked next scored point in the quarter and 92 were followed by a point with a timeout. Teams broke again on 237 of the remaining 643 opportunities (36.9%).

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

The second break rate exceeded the first in every season. The pooled difference was 6.6 percentage points (95% confidence interval 5.0 to 8.3). In the [season data](break_rates.csv), each point with at least one offensive turnover counts once. Dividing breaks by those points gives the defensive conversion rate. Both turnover frequency (38.2% to 43.7%) and conversion (64.7% to 71.6%) increased after one break.

The first break rate rose sharply in 2023, the year the league changed the pull rule. From 2023 through 2026 the adjusted annual changes were −0.32 percentage points for first breaks and +1.59 for second breaks. The confidence interval for their difference included zero. The data cannot isolate the rule change from other changes between seasons.

## Score, workload and wind

*Sections 5.3–5.4 and Table 3*

- The receiving team conceded a second break on 34.5% of opportunities when trailing (1,033 / 2,990) and 21.8% when tied or ahead (222 / 1,017). Among 3,585 points with prior records, the gap fell from 11.9 percentage points with season alone to 1.2 after adjusting for teams, recent performance, depth and game conditions (95% confidence interval −2.5 to 4.8).
- The rate was similar after a point with two possessions (31.3%) and one with at least four (31.2%).
- In the [outdoor wind analysis](../research/break_runs/wind/README.md), the adjusted difference between strong lengthwise wind and calm conditions was +5.2 percentage points (95% confidence interval −4.1 to 14.4). Field orientation alone could not identify which team was playing upwind.

## Offensive substitutions and team depth

*Sections 4.3–4.6, 5.5–5.9 and 6.2, Tables 4–6*

We compare the receiving team's seven players at the previous goal with the seven at the next pull. We exclude points with a timeout on the current or previous point and keep earlier exclusions in force through the rest of the run. Of 4,007 second break opportunities, 1,716 in 454 games had both lineups, matching times, team histories and known wind or indoor status.

**Table 4** compares retaining the same seven (71.6% adjusted hold rate), making a partial change (71.0%) and replacing all seven (61.5%). The adjusted difference between partial and full changes was 9.4 percentage points (95% confidence interval 3.1 to 15.8). More holds without a turnover accounted for the gap.

**Table 5** uses the same points and estimates each substitution count separately. This changes the estimates for zero and seven slightly.

| Changes after one break | Holds / points | Observed hold rate | Adjusted hold rate |
|---:|---:|---:|---:|
| 0 | 152 / 226 | 67.3% | 72.0% |
| 1 | 153 / 216 | 70.8% | 73.4% |
| 2 | 156 / 215 | 72.6% | 70.6% |
| 3 | 115 / 145 | 79.3% | 76.4% |
| 4 | 78 / 109 | 71.6% | 67.5% |
| 5 | 88 / 118 | 74.6% | 73.9% |
| 6 | 91 / 143 | 63.6% | 64.1% |
| 7 | 335 / 544 | 61.6% | 61.0% |

The model compares substitution counts over the same distribution of teams, game situations, recent team performance, workload, weather and offensive depth. We estimate depth by counting players from the previous game's rotation whose combined throwing and receiving contribution per offensive start exceeded the league mean. Each player needed at least ten eligible starts in the preceding 365 days.

The difference between three changes and seven was 15.5 percentage points (95% confidence interval 5.9 to 25.0). It was the only pair that remained significant after correcting for 28 comparisons. The [comparison table](substitutions.csv) reports the seven contrasts with a full change, including pointwise intervals and Holm-adjusted *p* values. Differences use unrounded estimates.

**Table 6** compares lineups at different workloads, levels of depth and times remaining. We found no clear threshold for replacing all seven. Using throws and possessions without requiring agreement on elapsed time expanded the sample to 2,685 points and reduced the partial-versus-full gap to 5.8 percentage points. Individual count comparisons also depended on how we handled timeouts.

On the other side of the disc, increasing the number of above-average offensive players on the pulling line showed little association with a second break. The adjusted difference from leaving that count unchanged was 0.01 percentage points (95% confidence interval −6.0 to 6.0).

## Supporting materials

[Methods and model outputs](../research/break_runs/README.md) · [Earlier class presentation](../research/break_runs/Professional_Ultimate_Frisbee_Player_Substitution_Analysis.pptx) · [Repository home](../README.md)

The presentation predates the analysis of individual substitution counts and player contribution.

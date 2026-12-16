# Early studies of UFA break runs

These December 6–7, 2026 analyses predate the exact substitution counts and offensive depth model. See the [current study](../../Break_Runs/README.md) for the results reported in the paper.

## Multiseason follow-up, December 7

The [December 7 report](UFA_Break_Run_Followup_Results.docx) covers **821 audited regular-season games from 2021–2026**. The [full Markdown report](followup_findings.md) contains the detailed analysis.

- **250 versus 252 reconciled:** the original rolling timeout filter removes 41 prior successes and admits 43 later opportunities: **250 − 41 + 43 = 252**. Those rows were separate samples, not a nested funnel. The new linked cohort forbids re-entry within a run; 2026 stages are **822/3,053, 237/643, 78/200, and 33/65** through the fourth break. These are explicitly different cohorts.
- **Significance:** only the first-to-second-break rate increase is significant in 2026 after correcting three comparisons. The same conclusion holds with the original rolling filter and with timeout-affected points included. These tests do not isolate momentum.
- **Year comparisons:** the first-break rate rises from **21.5% in 2022 to 26.3% in 2023** (adjusted p = 0.00026), the only significant adjacent-year contrast among 20. It survives a stable-team-ID sensitivity. Coverage exclusions are reported by season.
- **Who plays next:** groups are now **0, 1–3, 4–6 and 7** changes. After two breaks, the report separately compares the next lineup with the original and previous starting sevens, and counts original players returning after sitting.
- **Workload and outcomes:** possession counts and a throws-by-possessions grid supplement throw counts. More work correlates with more changes. In an exploratory adjusted model, all-seven changes are associated with **7.5 percentage points fewer holds** than no changes (95% interval −12.4 to −2.7; adjusted p = 0.007). This is not a causal or optimal-policy result, and the 2026-only estimate is not significant.

The three samples serve different purposes: the original rolling sample preserves descriptive comparisons, the linked sample follows eligible runs forward, and the outcome sample includes current-point timeouts to avoid filtering on events after the lineup decision. See the report for exact definitions and denominators.

Evidence and reproduction: [protocol](followup_protocol.json), [complete results](followup_results.json), [source audit](followup_audit.json), [historical export receipt](historical_source_receipt.json), and [independent raw-event verification](followup_verification.json). Verification reconciled 32,092 known run stages against both raw streams, 8,710 lineup comparisons, 28,957 workload comparisons, and 1,848 three-lineup comparisons; all 20 regression tests passed.

```sh
.venv/bin/python -m unittest discover -s research/break_runs -p 'test_*.py'
.venv/bin/python research/break_runs/followup_data.py
.venv/bin/python research/break_runs/followup_stats.py
.venv/bin/python research/break_runs/check_followup.py
.venv/bin/python research/break_runs/write_followup.py --figures
# Generate the Word/Markdown report with the bundled document Python runtime:
# <bundled-python> research/break_runs/write_followup.py
```

The historical raw files and original 2026 source files are required to reproduce. The historical import and source manifest preserve the read-only database export. Original pilot and first descriptive outputs remain available as earlier snapshots; the original descriptive entry point remains restricted to 2026 by default.

All 27 franchises have home and away wind estimates across 597 outdoor games. Teams broke again on 38.9% of chances in strong wind along the field and 31.2% in calm conditions. The adjusted difference was inconclusive (+5.2 percentage points, p = 0.274). Of the 821 audited games, 20 were confirmed indoors and 204 have unresolved wind exposure. Team attacking ends still need compass labels to test upwind break runs. Player quality, cumulative workload and a Miller–Sanjurjo-adjusted momentum analysis remain open. The rehearsal PowerPoint and archived coaching update reflect earlier results. [Wind analysis](wind/README.md) · [All 27 teams](wind/team_wind_summary.csv) · [Archived coaching update](Archive/UFA_Break_Run_Coaching_Update.docx)

## Original pilot, December 6

This exploratory pilot used the 2026 ShownSpace schedule and UFA point-event logs. The earlier xCP study remains separate.

**Break clustering is visible in the data.** A break followed a break on 39.6% of eligible points, compared with 30.6% after a hold. The difference is 9.0 percentage points, with a 95% whole-game bootstrap interval of 5.6–12.4 points. This establishes an observed pattern worth explaining; it does not identify momentum as its cause.

![Initial break-run comparison](break_run_pilot.png)

## Research question and mechanism

How much of the tendency for UFA breaks to occur consecutively is associated with attacking direction, returning lineups and timeouts? Is there additional serial dependence after those factors and team strength are accounted for?

A break means the team that **started the point pulling** scores. A hold means the receiving team scores. A repeat break is another break by that same team on the immediately following point. Receiving and pulling roles refer to that point, not a permanent classification of players as O-line or D-line specialists.

The wind mechanism needs a precise condition: **an upwind break gives the same team a downwind attacking direction on its next defensive point**, while the next receiving line attacks upwind. A downwind break reverses that advantage. UFA rule 6.1.2 specifies the scoring team's pull location; rule 5.3.3 resets starting positions and receiving choices each quarter. The dataset reconstructs anonymous physical ends A/B, not compass directions. Ordinary throw coordinates are normalized to the attacking direction and cannot directly establish wind.

## What the pilot found

### The break-rate gap survives basic sensitivity checks

| Eligible comparison | After a break | After a hold | Difference | 95% game-bootstrap interval |
|---|---:|---:|---:|---:|
| Main matched points | 39.6% (595/1,501) | 30.6% (925/3,023) | +9.0 pp | +5.6 to +12.4 pp |
| Both clocks before the final 60 seconds | 40.2% (569/1,414) | 31.0% (879/2,836) | +9.2 pp | +5.7 to +12.7 pp |
| Exact agreement between team clocks on both points | 37.9% (337/890) | 30.6% (560/1,828) | +7.2 pp | +2.8 to +11.6 pp |

The main cohort contains **5,059 scored points and 4,524 adjacent scored-point pairs across 127 games**. Period-ending points without a score are censored, not counted as holds. A point pair never crosses a quarter boundary or a missing/ambiguous point. The main comparison is unadjusted and can reflect different teams, directions, lineup choices, fatigue and tactics.

### Line substitutions are measurable, and full repeats are uncommon

After a break, the exact seven who **finished** the broken receiving point returned to start the next point in **85/1493** known comparisons (5.7%). The exact seven who finished the scoring defensive point returned in **46/1488** (3.1%).

Using the seven who **started** the prior point instead, the corresponding counts are **152/1492** and **54/1488**. Timeouts and injuries can change who finishes a point, so both definitions are retained. These are exact seven-player matches; one substitution is already a changed lineup. The next model should use overlap from 0 through 7 and player identities, rather than reducing all partial repeats to one category.

| Prior closing line compared with next starting line | Next break, unchanged seven | Next break, one or more substitutions | Difference | 95% game-bootstrap interval |
|---|---:|---:|---:|---:|
| Broken receiving team | 38.8% (33/85) | 39.8% (560/1,408) | -0.9 pp | -12.1 to +9.9 pp |
| Scoring defensive team | 30.4% (14/46) | 39.9% (575/1,442) | -9.4 pp | -24.1 to +5.9 pp |

Both intervals include zero, and the full-repeat samples are small. These observational comparisons do not show that a substitution helps or hurts. Recorded lineups contradicted by actual throw participants are treated as unknown for lineup comparisons; the point result remains eligible.

### The turnover direction proxy needs validation

For each physical attacking end, calculate turnovers divided by resolved possessions, retaining the raw counts as well. Raw counts alone confound difficulty with opportunity. To avoid labeling a point's direction using its own outcome, the pilot uses the **opposite half** to identify the supposedly harder end.

The two halves identify the same harder end in **66 of 127 games**, with a correlation of **0.15** between their signed turnover-rate differences. This weak overall persistence can reflect noisy estimates, changing conditions, team/line mix or genuinely little directional difference. It does not validate a wind measure.

Only **166 post-break pairs across 20 games** meet the conservative requirement of at least 20 resolved possessions in each direction in the other half. The inferred harder-end versus easier-end continuation contrast is -10.8 points, with a wide interval spanning zero. Restricting evaluation to the second half changes its sign. **The pilot has not established the predicted wind effect.** The supporting subset is small and favors games with more possession changes.

The original pilot used turnovers to infer the harder end. The weather follow-up uses independent hourly wind and field orientation for 597 outdoor games. It compares strong wind along the field against calm outdoor conditions. Linking the pulling team to a compass end is the remaining step for an upwind or downwind comparison. [Weather follow-up](wind/README.md)

### Timeout timing is the main measurement gap

Among the 1,501 eligible post-break points, **156** contain a timeout marker somewhere in the next point. Only **13** have one before that team's first recorded action; that still does not prove it occurred before the pull. There are **zero unambiguous between-point markers** in this matched subset. This is a recording/identification limitation, not a claim that coaches never call timeouts between points.

Next-point break rates are 65.4% with any in-point timeout marker and 36.7% without one. **That comparison is not a timeout effect:** a turnover can occur first, followed by a timeout to substitute an offensive unit. Validate who called the timeout, possession at the call, its timing relative to the pull, and resulting substitutions before testing whether timeouts interrupt runs.

### The initial streak screen is not a momentum estimate

Miller–Sanjurjo explains why a finite-sequence streak statistic must be compared with its appropriate null distribution. The pilot uses 5,000 permutations within complete game-quarter sequences and recomputes the same statistic after each shuffle. This applies the finite-sequence principle under an **exchangeable-break** null. It does not assume a universal percentage-point correction.

On **4,199 transitions in 463 complete quarters from 126 games**, the observed after-break versus after-hold gap is **8.16 points**. The mean permutation gap is **2.16 points**, leaving **6.01 points** above that restrictive null (upper-tail Monte Carlo p = 0.0002). A positive null mean is possible here because the statistic pools quarters with different break totals. This is evidence against that simple exchangeability model, not a test isolating psychological momentum.

A second exploratory simulation allows game, pulling-team and physical-end differences. It updates which team pulls after every simulated hold/break and flips physical ends after goals. Its state probabilities are fitted on the same data and shrunk toward the game's overall break rate. The results change materially with shrinkage:

| Pseudo-points used for shrinkage | Mean simulated gap | Observed minus simulated mean | 95% simulation range for the gap |
|---:|---:|---:|---:|
| 10 | +5.34 pp | +2.82 pp | +2.18 to +8.41 pp |
| 20 | +3.29 pp | +4.88 pp | +0.22 to +6.34 pp |
| 40 | +1.76 pp | +6.41 pp | -1.25 to +4.90 pp |

These are simulation ranges, not confidence intervals or calibrated adjusted tests. Lineups and timeouts are not included. The variation is a reason to validate and lock the baseline before estimating residual streak dependence. The initial attempted scorer-shuffle was discarded because it did not preserve the receiving-team advantage; no conclusion uses it.

## Concrete games for film review

The following runs are supported by both event streams. Scores below are **home–away**. They are candidates for reviewing lineup returns and timeout coding on film. The [weather follow-up](wind/README.md) includes estimates at the starts of all three games.

| Game | Quarter | Team making breaks | Consecutive breaks | Score before → after |
|---|---:|---|---:|---:|
| 2026-05-02-CHI-MIN | Q1 | Minnesota Wind Chill | 8 | 1–3 → 9–3 |
| 2026-07-11-PIT-IND | Q1 | Indianapolis AlleyCats | 7 | 1–1 → 8–1 |
| 2026-05-16-LV-ATX | Q1 | Austin Sol | 6 | 0–0 → 6–0 |

All observed runs of at least three validated consecutive breaks, with exact point IDs, are saved in [review_examples.json](review_examples.json).

## Data available and exclusions

The existing schedule contains 132 final 2026 regular-season games; 131 have preserved logs. Four games fail cross-stream final-score reconciliation and are excluded. After restricting to regulation and matching scores, roles and turnover accounting, 84 point contexts are excluded and 403 matched unscored period-ending points are censored. This leaves the 127-game pilot. Clock disagreements are preserved and examined in a stricter sensitivity, because the same score-matched point can have different team-entered clocks.

The December 6 live DBeaver inspection found **759 games from 2021–2025** and **42 games from 2026** in `prod.game_events_raw`. Those are available-source counts, not yet an audited multiseason cohort. The larger preserved 2026 logs supply this pilot. No production records, ShownSpace metrics, app runtime or earlier study results were changed.

## Next research stage

1. Validate physical-end reconstruction, timeout timing/caller and lineup changes against film for the listed runs and a sample without long runs. Obtain independent weather and field orientation before declaring windy and calm groups.
2. Extend the audited event parser to the available 2021–2025 records and lock season/rule eligibility. Keep a later season for confirmation; treat this explored 2026 cohort as exploratory.
3. Fit nested models on the same eligible point pairs: team/opponent and game context; then direction; then lineup identities, overlap and workload; then eligible timeout timing; then prior-break history. Evaluate held-out log loss/Brier and marginal rate differences with game-grouped uncertainty. Coefficient changes across these models are descriptive adjustments, not additive causal percentages of a run.
4. Simulate the complete point process under the locked no-streak model, including changing receivers, attacking ends, score/time and lineup/timeout policies or clearly stated conditioning. Recompute streak eligibility and refit the analysis in each simulation. Test longer runs and independently verified calm games as prespecified secondary analyses. Call a remaining effect **residual serial dependence** unless stronger evidence supports a momentum interpretation.

## Reproduce and inspect

```sh
.venv/bin/python -m unittest discover -s research/break_runs -p 'test_*.py'
.venv/bin/python research/break_runs/analyze.py
.venv/bin/python research/break_runs/write_summary.py
```

The [protocol](protocol.json) records definitions and exploratory amendments. [results.json](results.json) contains counts, rates, bootstrap intervals and null screens. [audit.json](audit.json) records exclusions and verified input hashes. [source_receipt.json](source_receipt.json) and [database_checks.sql](database_checks.sql) retain the exact source coverage and live read-only queries. Per-point derived files are under the ignored `artifacts/` directory. The summary independently checks every saved pair against original start/goal event types in both team streams.

Sources: [2026 UFA rules](https://watchufa.com/sites/default/files/UFA%20Rule%20Book%202026.pdf), [Miller and Sanjurjo, Econometrica 2018](https://arxiv.org/pdf/1902.01265), [ShownSpace Game Center](https://shownspace.com/game-center/hub), and the preserved public UFA game-event source receipts.

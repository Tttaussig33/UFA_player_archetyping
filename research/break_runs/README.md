# Break runs · Analysis code

**[Study guide and results](../../Break_Runs/README.md)** · [Season data](../../Break_Runs/break_rates.csv) · [Lineup data](../../Break_Runs/substitutions.csv)

## Where to find each result

| Paper section | Analysis | Supporting files |
|---|---|---|
| 3 and 4.1 · Data and run definitions | Reconcile game logs, link points within a quarter and apply timeout rules | [Cohort construction](followup_data.py) · [Coverage by season](followup_audit.json) · [Checks](check_followup.py) |
| 5.1 · Table 1 and Figure 1 | Break rates by run length, season trends and first throwing location | [Stage estimates](followup_results.json) · [Season models](outcome_extensions.py) · [Year results](outcome_extensions.json) |
| 5.2–5.3 · Tables 2–3 | Turnovers, defensive conversion, game-level resampling, score and workload | [Point counts and intervals](paper_counts.py) · [Season counts](../../Break_Runs/break_rates.csv) |
| 5.4 · Wind | Match field orientation to estimated wind at game time | [Method](wind/README.md) · [Model](wind/repeat_breaks.py) · [Results](wind/repeat_break_results.json) |
| 4.3–4.5 and 5.5–5.6 · Tables 4–5 | Offensive depth, partial and full changes, exact counts and same-team comparisons | [Depth](depth_inputs.py) · [Lineup models](coaching_decisions.py) · [Estimates](coaching_decisions.json) |
| 5.3 and 5.7–5.9 · Table 6 | Score, combined workload and depth, clock duration, timeout timing and changes to the defensive lineup | [Models](coaching_decisions.py) · [Estimates](coaching_decisions.json) |

Of 32,392 scored regulation points, 32,092 had a known run length and 25,628 satisfied the linked timeout criteria. The season CSV covers only the first two stages. Once an ineligible point interrupts a run, later points in that run cannot re-enter the sample.

The primary lineup comparison uses decisions known at the pull. Exclude recorded timeouts from the start of a first break through the next pull and retain later timeouts. Of 4,721 points, 4,682 had both lineups, 4,176 also had the required team histories and 3,133 across 545 games also had wind estimates or verified indoor status. Tables 4–6 use those 3,133 points. The linked sample remains the basis of Tables 1–3 and the score and wind comparisons.

In [coaching_decisions.json](coaching_decisions.json), `policy.main` compares the three lineup choices and separates clean holds from holds after regaining possession. `exact.main` compares all eight counts. `workload_and_depth` supplies Table 6, with interactions between each choice and both previous throws and depth. Each predicted rate averages over the other covariates. The four scenarios give 12 exploratory pairwise tests with a separate Holm correction. `contexts` tests four factors separately, including quarter clock. `duration_check` uses positive clock differences that agree in both streams. `defense` reports turnover, conditional conversion and overall break models. `score_models`, `score_within_game`, `within_game_policy` and `within_game_unchanged` cover the other comparisons.

The lineup rule changed after examination of the initial estimates. `linked_no_timeout` retains the earlier 2,685-point sample. `no_next_timeout` excludes the 352 points with a call during the next point, and `entire_run_no_timeout` also removes later calls through the next hold or quarter end from the linked sample. `timeouts` separately audits both streams with no timeout exclusions. Per the [UFA game event reference](https://www.docs.ufastats.com/events), types 3 and 5 describe calls during play. We count a type 3 in the offense’s stream once per point and check against type 5 in the opposing log. A lack of between-point markers cannot establish that no timeouts occurred between points. The older lineup comparisons in [outcome_extensions.json](outcome_extensions.json) document earlier work.

## Verify the aggregate tables

Run from the repository root with Python 3. The [export script](export_tables.py) uses only the standard library. It checks both CSVs against the saved model output and game audit without accessing player records or rewriting files.

```sh
python3 research/break_runs/export_tables.py --check
```

The season table counts points with at least one turnover. Conversion is breaks divided by those points. In the lineup table, `vs_seven_pp` is the adjusted hold probability for the indicated count minus the probability for seven changes, in percentage points. The interval and Holm-adjusted *p* value are blank for the reference group. To regenerate both CSVs from the saved estimates, omit `--check`.

## Refit using the local research data

The analysis environment uses Python 3.12, NumPy, pandas and SciPy. The first test command runs on synthetic examples. Full estimation and some wind tests also require the preserved game logs under `research/dead_disc_study/raw_events/` and `research/break_runs/artifacts/historical_raw/`, the local CSV exports in `data/database-exports/2026-10-12/` and the audited point files in `research/break_runs/artifacts/`. Those data are excluded from Git. The [2026 receipt](source_receipt.json) and [historical receipt](historical_source_receipt.json) document source coverage.

```sh
.venv/bin/python -m unittest discover -s research/break_runs -p 'test_*.py'
.venv/bin/python -m unittest discover -s research/break_runs/wind -p 'test_*.py'
.venv/bin/python research/break_runs/paper_counts.py
.venv/bin/python research/break_runs/presentation_regressions.py
.venv/bin/python research/break_runs/outcome_extensions.py
.venv/bin/python research/break_runs/check_outcome_extensions.py
.venv/bin/python research/break_runs/coaching_decisions.py > research/break_runs/coaching_decisions.json
.venv/bin/python research/break_runs/export_tables.py --check
```

The regression scripts and the redirected coaching analysis refresh the saved estimates. To rebuild the underlying point files first, run [followup_data.py](followup_data.py), [followup_stats.py](followup_stats.py) and [check_followup.py](check_followup.py) in that order. The [wind methods](wind/README.md) give the steps for rebuilding weather estimates.

## Earlier analyses

[2026 pilot and December follow-up](early_findings.md) · [Descriptive analysis](descriptive_findings.md) · [Grouped lineup report](followup_findings.md) · [Class presentation](Professional_Ultimate_Frisbee_Player_Substitution_Analysis.pptx)

The earlier analyses use different eligibility rules or substitution groups. Their estimates document how the study developed.

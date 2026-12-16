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
| 5.3 and 5.7–5.9 · Table 6 | Score, workload, depth, timeout rules and changes to the pulling line | [Models](coaching_decisions.py) · [Estimates](coaching_decisions.json) |

Of 32,392 scored regulation points, 32,092 had a known run length and 25,628 satisfied the linked timeout criteria. The season CSV covers only the first two stages. Once an ineligible point interrupts a run, later points in that run cannot re-enter the sample.

The primary lineup models apply the same linked timeout rule and focus on the 4,007 opportunities immediately following one break. Of these, 2,588 had both lineups and matching elapsed times, 2,318 also had team histories and 1,716 had wind data or verified indoor status. Those 1,716 points in 454 games are the basis for Tables 4–6.

In [coaching_decisions.json](coaching_decisions.json), `policy.main` summarizes the three choices, `exact.main` compares all eight counts and `contexts` gives the situation-specific predictions. The `score_models`, `score_within_game`, `within_game_policy` and `defense` results cover the other comparisons. For each lineup model, `original_timeout_rule` reproduces the earlier 1,977-point sample in [outcome_extensions.json](outcome_extensions.json). The `entire_run_no_timeout` check also drops runs with later timeouts.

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

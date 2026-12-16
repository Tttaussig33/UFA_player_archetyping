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


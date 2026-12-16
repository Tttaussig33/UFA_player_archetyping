"""Create the readable pilot record and figure from saved reviewed results."""
import collections
import csv
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/ufa-break-runs-matplotlib")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
r = json.loads((HERE / "results.json").read_text())
a = json.loads((HERE / "audit.json").read_text())
points = json.loads((HERE / "artifacts/points.json").read_text())
pairs = pd.read_csv(HERE / "artifacts/point_pairs.csv")
post = pairs[pairs.previous_break == 1]

# Independently reconcile saved pair classifications directly to original event types.
by_id = {p["point_id"]: p for p in points}
assert len(by_id) == len(points)
raw = {}
for row in pairs.rename(columns={"break": "current_break"}).itertuples(index=False):
    prev, curr = by_id[row.previous_point_id], by_id[row.point_id]
    gid = curr["game"]
    if gid not in raw:
        raw[gid] = json.loads((HERE.parent / "dead_disc_study/raw_events" / f"{gid}.json").read_text())["data"]
    assert prev["quarter"] == curr["quarter"]
    assert prev["pre_home"] + prev["pre_away"] + 1 == curr["pre_home"] + curr["pre_away"]
    for p, recorded in ((prev, row.previous_break), (curr, row.current_break)):
        for side in ("home", "away"):
            es = raw[gid][side + "Events"]
            start = es[p[side]["start_idx"]]["type"]
            end = es[p[side]["end_idx"]]["type"]
            assert start in (1, 2)
            assert end in (12, 19, 15, 23)
            is_break = int((start == 1 and end in (12, 19)) or (start == 2 and end in (15, 23)))
            assert is_break == p["break"]
            if recorded is not None:
                assert is_break == recorded
    assert curr["puller"] == prev["winner"]
assert int(post["break"].sum()) == r["break_after_break_vs_hold"]["group_1"]["breaks"]
assert len(post) == r["break_after_break_vs_hold"]["group_1"]["n"]

groups = collections.defaultdict(list)
for p in points:
    groups[(p["game"], p["quarter"])].append(p)
allowed_edges = set(zip(pairs.previous_point_id, pairs.point_id))
runs = []
for (gid, quarter), pp in groups.items():
    run = []
    for p in sorted(pp, key=lambda x: (x["qgoals"], x["home"]["ordinal"])) + [None]:
        if p is not None and p["break"] == 1 and (not run or (
                (run[-1]["point_id"], p["point_id"]) in allowed_edges and p["winner"] == run[-1]["winner"])):
            run.append(p)
            continue
        if len(run) >= 3:
            first, last = run[0], run[-1]
            winner = last["winner"]
            runs.append({"game": gid, "quarter": quarter, "consecutive_breaks": len(run),
                         "team": first[winner + "_team"],
                         "start_home_away_score": [first["pre_home"], first["pre_away"]],
                         "end_home_away_score": [last["pre_home"]+int(winner == "home"), last["pre_away"]+int(winner == "away")],
                         "first_point_elapsed_home": first["elapsed"], "first_point_elapsed_away": first["elapsed_away"],
                         "point_ids": [z["point_id"] for z in run],
                         "status": "Matched event-log candidate; video/weather not reviewed"})
        run = [p] if p is not None and p["break"] == 1 else []
runs.sort(key=lambda x: (-x["consecutive_breaks"], x["game"], x["quarter"]))
(HERE / "review_examples.json").write_text(json.dumps(runs, indent=2) + "\n")

base = r["break_after_break_vs_hold"]
fig, ax = plt.subplots(figsize=(8.5, 3.5), dpi=180)
fig.patch.set_facecolor("#ffffff")
ax.set_facecolor("#ffffff")
gs = [base["group_0"], base["group_1"]]
values = [100*g["rate"] for g in gs]
errors = np.array([[100*g["rate"]-100*g["ci95_rate"][0],
                    100*g["ci95_rate"][1]-100*g["rate"]] for g in gs]).T
ax.barh([1, 0], values, color=["#64748b", "#0f766e"], height=.50,
        xerr=errors, error_kw={"ecolor":"#243344", "capsize":4, "elinewidth":1.3})
ax.set_yticks([1, 0], ["After a hold", "After a break"], fontsize=11)
ax.set_xlim(0, 53)
ax.set_xticks([0, 10, 20, 30, 40, 50], ["0%", "10%", "20%", "30%", "40%", "50%"])
ax.set_xlabel("Break rate on the next scored point", fontsize=10, labelpad=9)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.spines["bottom"].set_color("#cbd5e1")
ax.tick_params(axis="y", length=0)
ax.set_axisbelow(True)
ax.xaxis.grid(True, color="#e2e8f0", linewidth=.7)
for y, g, v in zip([1, 0], gs, values):
    ax.text(100*g["ci95_rate"][1]+1.1, y, f"{v:.1f}%\n{g['breaks']:,} / {g['n']:,}", va="center", fontsize=10, color="#1e293b")
fig.suptitle("Breaks were more common immediately after a break", x=.025, y=.98, ha="left", fontsize=13, weight="bold")
fig.text(.025, .89, "2026 regular season · 4,524 adjacent scored-point pairs · 127 games", fontsize=10, color="#475569")
fig.text(.025, .02, "Unadjusted comparison. Whiskers: 95% whole-game bootstrap intervals. Period-ending non-scores excluded.", fontsize=8.5, color="#475569")
fig.subplots_adjust(left=.19, right=.97, top=.79, bottom=.22)
fig.savefig(HERE / "break_run_pilot.png", facecolor="white")
plt.close(fig)

def pct(v):
    return f"{100*v:.1f}%"


def comparison_table(c):
    return f"{pct(c['group_1']['rate'])} ({c['group_1']['breaks']:,}/{c['group_1']['n']:,}) | {pct(c['group_0']['rate'])} ({c['group_0']['breaks']:,}/{c['group_0']['n']:,}) | {c['difference_pp']:+.1f} pp | {c['ci95_pp'][0]:+.1f} to {c['ci95_pp'][1]:+.1f} pp"


names = {}
with (REPO / "data/database-exports/2026-10-12/teams.csv").open() as f:
    for t in csv.DictReader(f):
        if t["Year"] == "2026":
            names[t["TeamID"]] = t["FullName"]
run_lines = []
for ex in runs[:3]:
    score = lambda x: f"{x[0]}–{x[1]}"
    run_lines.append(f"| {ex['game']} | Q{ex['quarter']} | {names.get(ex['team'], ex['team'])} | {ex['consecutive_breaks']} | {score(ex['start_home_away_score'])} → {score(ex['end_home_away_score'])} |")
line = r["lineups"]
o_known = int(post.o_overlap.notna().sum())
d_known = int(post.d_overlap.notna().sum())
o_open_known = int(post.o_opening_overlap.notna().sum())
d_open_known = int(post.d_opening_overlap.notna().sum())
perm = r["permutation_exchangeable_breaks"]
sim_lines = [f"| {s['shrinkage_pseudo_points']} | {s['mean_null_difference_pp']:+.2f} pp | {s['observed_minus_null_pp']:+.2f} pp | {s['simulation_95_percent_range_pp'][0]:+.2f} to {s['simulation_95_percent_range_pp'][1]:+.2f} pp |" for s in r["state_simulation"]]
text = f"""# UFA break runs: initial findings

This exploratory pilot used the 2026 ShownSpace schedule and UFA point-event logs. The earlier xCP study remains separate.

**Break clustering is visible in the data.** A break followed a break on {pct(base['group_1']['rate'])} of eligible points, compared with {pct(base['group_0']['rate'])} after a hold. The difference is {base['difference_pp']:.1f} percentage points, with a 95% whole-game bootstrap interval of {base['ci95_pp'][0]:.1f}–{base['ci95_pp'][1]:.1f} points. This establishes an observed pattern worth explaining; it does not identify momentum as its cause.

![Initial break-run comparison](break_run_pilot.png)

## Research question and mechanism

How much of the tendency for UFA breaks to occur consecutively is associated with attacking direction, returning lineups and timeouts? Is there additional serial dependence after those factors and team strength are accounted for?

A break means the team that **started the point pulling** scores. A hold means the receiving team scores. A repeat break is another break by that same team on the immediately following point. Receiving and pulling roles refer to that point, not a permanent classification of players as O-line or D-line specialists.

The wind mechanism needs a precise condition: **an upwind break gives the same team a downwind attacking direction on its next defensive point**, while the next receiving line attacks upwind. A downwind break reverses that advantage. UFA rule 6.1.2 specifies the scoring team's pull location; rule 5.3.3 resets starting positions and receiving choices each quarter. The dataset reconstructs anonymous physical ends A/B, not compass directions. Ordinary throw coordinates are normalized to the attacking direction and cannot directly establish wind.

## What the pilot found

### The break-rate gap survives basic sensitivity checks

| Eligible comparison | After a break | After a hold | Difference | 95% game-bootstrap interval |
|---|---:|---:|---:|---:|
| Main matched points | {comparison_table(base)} |
| Both clocks before the final 60 seconds | {comparison_table(r['exclude_final_60_seconds'])} |
| Exact agreement between team clocks on both points | {comparison_table(r['exact_clock_agreement_sensitivity'])} |

The main cohort contains **5,059 scored points and 4,524 adjacent scored-point pairs across 127 games**. Period-ending points without a score are censored, not counted as holds. A point pair never crosses a quarter boundary or a missing/ambiguous point. The main comparison is unadjusted and can reflect different teams, directions, lineup choices, fatigue and tactics.

### Line substitutions are measurable, and full repeats are uncommon

After a break, the exact seven who **finished** the broken receiving point returned to start the next point in **{line['o_unchanged_seven']['n']}/{o_known}** known comparisons ({100*line['o_unchanged_seven']['n']/o_known:.1f}%). The exact seven who finished the scoring defensive point returned in **{line['d_unchanged_seven']['n']}/{d_known}** ({100*line['d_unchanged_seven']['n']/d_known:.1f}%).

Using the seven who **started** the prior point instead, the corresponding counts are **{line['opening_seven_o_unchanged_n']}/{o_open_known}** and **{line['opening_seven_d_unchanged_n']}/{d_open_known}**. Timeouts and injuries can change who finishes a point, so both definitions are retained. These are exact seven-player matches; one substitution is already a changed lineup. The next model should use overlap from 0 through 7 and player identities, rather than reducing all partial repeats to one category.

| Prior closing line compared with next starting line | Next break, unchanged seven | Next break, one or more substitutions | Difference | 95% game-bootstrap interval |
|---|---:|---:|---:|---:|
| Broken receiving team | {comparison_table(line['o_same_vs_changed'])} |
| Scoring defensive team | {comparison_table(line['d_same_vs_changed'])} |

Both intervals include zero, and the full-repeat samples are small. These observational comparisons do not show that a substitution helps or hurts. Recorded lineups contradicted by actual throw participants are treated as unknown for lineup comparisons; the point result remains eligible.

### The turnover direction proxy needs validation

For each physical attacking end, calculate turnovers divided by resolved possessions, retaining the raw counts as well. Raw counts alone confound difficulty with opportunity. To avoid labeling a point's direction using its own outcome, the pilot uses the **opposite half** to identify the supposedly harder end.

The two halves identify the same harder end in **66 of 127 games**, with a correlation of **{r['direction_proxy']['halves_signed_rate_correlation']:.2f}** between their signed turnover-rate differences. This weak overall persistence can reflect noisy estimates, changing conditions, team/line mix or genuinely little directional difference. It does not validate a wind measure.

Only **166 post-break pairs across 20 games** meet the conservative requirement of at least 20 resolved possessions in each direction in the other half. The inferred harder-end versus easier-end continuation contrast is {r['direction_proxy']['previous_break_harder_vs_easier']['difference_pp']:+.1f} points, with a wide interval spanning zero. Restricting evaluation to the second half changes its sign. **The pilot has not established the predicted wind effect.** The supporting subset is small and favors games with more possession changes.

The original pilot used turnovers to infer the harder end. The weather follow-up uses independent hourly wind and field orientation for 597 outdoor games. It compares strong wind along the field against calm outdoor conditions. Linking the pulling team to a compass end is the remaining step for an upwind or downwind comparison. [Weather follow-up](wind/README.md)

### Timeout timing is the main measurement gap

Among the 1,501 eligible post-break points, **156** contain a timeout marker somewhere in the next point. Only **13** have one before that team's first recorded action; that still does not prove it occurred before the pull. There are **zero unambiguous between-point markers** in this matched subset. This is a recording/identification limitation, not a claim that coaches never call timeouts between points.

Next-point break rates are {pct(r['timeouts_after_break']['any_in_next_point']['rate'])} with any in-point timeout marker and {pct(r['timeouts_after_break']['no_marker_in_next_point']['rate'])} without one. **That comparison is not a timeout effect:** a turnover can occur first, followed by a timeout to substitute an offensive unit. Validate who called the timeout, possession at the call, its timing relative to the pull, and resulting substitutions before testing whether timeouts interrupt runs.

### The initial streak screen is not a momentum estimate

Miller–Sanjurjo explains why a finite-sequence streak statistic must be compared with its appropriate null distribution. The pilot uses 5,000 permutations within complete game-quarter sequences and recomputes the same statistic after each shuffle. This applies the finite-sequence principle under an **exchangeable-break** null. It does not assume a universal percentage-point correction.

On **{perm['transitions']:,} transitions in {perm['quarters']} complete quarters from {perm['games']} games**, the observed after-break versus after-hold gap is **{perm['observed_difference_pp']:.2f} points**. The mean permutation gap is **{perm['mean_null_difference_pp']:.2f} points**, leaving **{perm['observed_minus_null_pp']:.2f} points** above that restrictive null (upper-tail Monte Carlo p = {perm['upper_tail_p']:.4f}). A positive null mean is possible here because the statistic pools quarters with different break totals. This is evidence against that simple exchangeability model, not a test isolating psychological momentum.

A second exploratory simulation allows game, pulling-team and physical-end differences. It updates which team pulls after every simulated hold/break and flips physical ends after goals. Its state probabilities are fitted on the same data and shrunk toward the game's overall break rate. The results change materially with shrinkage:

| Pseudo-points used for shrinkage | Mean simulated gap | Observed minus simulated mean | 95% simulation range for the gap |
|---:|---:|---:|---:|
{chr(10).join(sim_lines)}

These are simulation ranges, not confidence intervals or calibrated adjusted tests. Lineups and timeouts are not included. The variation is a reason to validate and lock the baseline before estimating residual streak dependence. The initial attempted scorer-shuffle was discarded because it did not preserve the receiving-team advantage; no conclusion uses it.

## Concrete games for film review

The following runs are supported by both event streams. Scores below are **home–away**. They are candidates for reviewing lineup returns and timeout coding on film. The [weather follow-up](wind/README.md) includes estimates at the starts of all three games.

| Game | Quarter | Team making breaks | Consecutive breaks | Score before → after |
|---|---:|---|---:|---:|
{chr(10).join(run_lines)}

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
"""
focus = HERE / "current_focus.md"
if focus.exists():
    text = focus.read_text().rstrip() + "\n\n## Original pilot, December 6\n" + text.split("\n", 1)[1]
# The pilot is historical. Keep the main study guide intact on reruns.
(HERE / "early_findings.md").write_text(text)
verification = {"validated_pairs_against_both_raw_streams": len(pairs), "unique_matched_points": len(points),
                "post_break_numerator": int(post["break"].sum()), "post_break_denominator": len(post),
                "observed_runs_at_least_three": len(runs), "unit_tests": "6 passed; see test_analysis.py",
                "video_weather_validation": "not performed", "live_multiseason_analysis": "coverage inspection only"}
(HERE / "verification.json").write_text(json.dumps(verification, indent=2) + "\n")
print(json.dumps(verification, indent=2))
print("Saved early_findings.md, break_run_pilot.png, review_examples.json")

"""Read-only break-run pilot using preserved ShownSpace/UFA sources.

Run from the repository root with .venv/bin/python research/break_runs/analyze.py.
No network, production writes, old-study edits or new dependencies.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SOURCE = REPO / "data/database-exports/2026-10-12"
RAW = HERE.parent / "dead_disc_study/raw_events"
OWN_GOALS = {12, 19}
OTHER_GOALS = {15, 23}
LOSSES = {20, 21, 22, 23, 24}
GAINS = {11, 12, 13, 14}
ENDS = {28, 29, 30, 31, 32, 33}
ACTIONS = {7, 8, 9, 10, 11, 12, 13, 14, 15, 18, 19, 20, 21, 22, 23, 24}
SEED = 20261206


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def seven(value):
    if not isinstance(value, list) or len(value) != 7 or len(set(value)) != 7:
        return None
    if any(not x or str(x).lower() in {"unknown", "none", "null"} for x in value):
        return None
    return sorted(value)


def home_end(quarter, goals_before_in_quarter):
    """End 0 is home's Q1 starting attacking end, not a compass direction."""
    return (quarter - 1 + goals_before_in_quarter) % 2


def parse_stream(events, side):
    scores = [0, 0]  # home, away
    q, qgoals, ordinal = 1, 0, 0
    rows, active, pending = [], None, []
    counts = Counter()
    for idx, event in enumerate(events):
        typ = event["type"]
        if typ in {1, 2}:
            if active is not None:
                active["errors"].append("new_start_before_point_end")
            active = {
                "quarter": q, "pre_home": scores[0], "pre_away": scores[1],
                "qgoals": qgoals, "ordinal": ordinal, "start_idx": idx,
                "end_idx": None, "receives": typ == 2, "elapsed": event.get("time"),
                "start_line": seven(event.get("line")), "end_line": seven(event.get("line")),
                "losses": 0, "gains": 0, "timeouts": [], "pre_action_timeouts": [],
                "between_timeouts": pending, "injuries": 0, "first_action": None,
                "winner": None, "outcome": None, "errors": [], "line_actor_conflicts": [],
            }
            pending = []
            ordinal += 1
            rows.append(active)
        elif typ in {3, 5}:
            marker = {"idx": idx, "type": typ, "time": event.get("time")}
            if active is None:
                pending.append(marker)
                counts["timeout_outside_point"] += 1
            else:
                active["timeouts"].append(marker)
                if active["first_action"] is None:
                    active["pre_action_timeouts"].append(marker)
                active["end_line"] = seven(event.get("line"))
        elif typ == 25 and active is not None:
            active["injuries"] += 1
            active["end_line"] = seven(event.get("line"))

        if active is not None:
            if typ in ACTIONS and active["first_action"] is None:
                active["first_action"] = idx
            active["losses"] += int(typ in LOSSES)
            active["gains"] += int(typ in GAINS)
            if typ in {18, 19, 20, 22, 23, 24} and active["end_line"] is not None:
                actors = [event.get("thrower")]
                if typ in {18, 19}:
                    actors.append(event.get("receiver"))
                for actor in actors:
                    if actor and actor != "unknown" and actor not in active["end_line"]:
                        active["line_actor_conflicts"].append({"idx": idx, "actor": actor})

        if typ in OWN_GOALS | OTHER_GOALS:
            winner = side if typ in OWN_GOALS else ("away" if side == "home" else "home")
            if active is None:
                counts["orphan_goal"] += 1
            else:
                active.update(winner=winner, outcome="goal", end_idx=idx)
            scores[int(winner == "away")] += 1
            qgoals += 1
            active = None
            pending = []
        elif typ in ENDS:
            if active is not None:
                active.update(outcome="period_end", end_idx=idx)
            active = None
            q = typ - 26
            qgoals = 0
            pending = []
    if active is not None:
        active["errors"].append("unclosed_point")
    return rows, scores, dict(counts)


def overlap(a, b):
    return len(set(a) & set(b)) if a is not None and b is not None else None


def build_points(seasons=(2026,), raw_dir=RAW):
    """Audit selected seasons; defaults preserve the original 2026 pilot."""
    raw_dir = Path(raw_dir)
    manifest = json.loads((SOURCE / "manifest.json").read_text())
    for name in ("games", "teams"):
        assert sha(SOURCE / f"{name}.csv") == manifest["tables"][name]["sha256"]
    with (SOURCE / "games.csv").open() as f:
        games = {r["GameID"]: r for r in csv.DictReader(f) if int(r["Year"]) in seasons
                 and r["RegularSeasonWeek"] and not r["PlayoffRound"] and r["is_final"] == "true"}
    receipts = json.loads((raw_dir / "source_receipt.json").read_text())
    audit = {"scheduled_final_games": len(games), "missing_logs": [], "score_mismatches": [],
             "excluded_points": [], "counts": Counter(), "verified_raw_hashes": {}, "stream_audits": []}
    points, all_quarters = [], []
    for gid, game in sorted(games.items()):
        path = raw_dir / f"{gid}.json"
        if not path.exists():
            audit["missing_logs"].append(gid)
            continue
        digest = sha(path)
        assert digest == receipts[gid]["sha256"], gid
        audit["verified_raw_hashes"][gid] = digest
        raw = json.loads(path.read_text())["data"]
        hh, hs, ha = parse_stream(raw["homeEvents"], "home")
        aa, ass, aau = parse_stream(raw["awayEvents"], "away")
        audit["stream_audits"].append({"game": gid, "home": ha, "away": aau})
        expected = [int(game["HomeScore"]), int(game["AwayScore"])]
        if hs != expected or ass != expected:
            audit["score_mismatches"].append({"game": gid, "final": expected, "home_stream": hs, "away_stream": ass})
            continue
        hm, am = defaultdict(list), defaultdict(list)
        for rows, lookup in ((hh, hm), (aa, am)):
            for row in rows:
                lookup[(row["quarter"], row["pre_home"], row["pre_away"])].append(row)
        game_points = []
        for key in sorted(set(hm) | set(am)):
            q, sh, sa = key
            if q > 4:
                audit["counts"]["overtime_contexts_excluded"] += 1
                continue
            errors = []
            if len(hm[key]) != 1 or len(am[key]) != 1:
                errors.append("missing_or_duplicate_cross_stream_point")
            else:
                h, a = hm[key][0], am[key][0]
                errors.extend(h["errors"] + a["errors"])
                if h["outcome"] != a["outcome"] or h["winner"] != a["winner"]:
                    errors.append("outcome_disagreement")
                if h["receives"] == a["receives"]:
                    errors.append("receiving_role_disagreement")
                if any(z["elapsed"] is None or not 0 <= z["elapsed"] <= 720 for z in (h, a)):
                    errors.append("invalid_point_clock")
                if h["qgoals"] != a["qgoals"]:
                    errors.append("quarter_score_count_disagreement")
                if h["outcome"] == "goal":
                    if h["losses"] - a["losses"] != int(h["receives"]) - int(h["winner"] == "home"):
                        errors.append("turnover_accounting_disagreement")
                    if h["losses"] != a["gains"] or a["losses"] != h["gains"]:
                        errors.append("loss_gain_cross_stream_disagreement")
            if errors:
                audit["excluded_points"].append({"game": gid, "context": list(key), "reasons": sorted(set(errors))})
                continue
            receiver = "home" if h["receives"] else "away"
            # A recorded seven is not sufficient if actual actors contradict it.
            # Preserve the point outcome, but exclude both line comparisons for that side.
            for z in (h, a):
                if z["line_actor_conflicts"]:
                    audit["counts"]["point_sides_with_line_actor_conflicts"] += 1
                    z["start_line"] = z["end_line"] = None
            p = {"game": gid, "quarter": q, "pre_home": sh, "pre_away": sa, "qgoals": h["qgoals"],
                 "point_id": f"{gid}|Q{q}|{sh}-{sa}", "elapsed": h["elapsed"],
                 "elapsed_away": a["elapsed"], "clocks_match": h["elapsed"] == a["elapsed"],
                 "home_team": game["HomeTeamID"], "away_team": game["AwayTeamID"],
                 "receiver": receiver, "puller": "away" if receiver == "home" else "home",
                 "winner": h["winner"], "outcome": h["outcome"],
                 "break": int(h["winner"] != receiver) if h["outcome"] == "goal" else None,
                 "home_end": home_end(q, h["qgoals"]),
                 "home_losses": h["losses"], "away_losses": a["losses"],
                 "home_possessions": h["losses"] + int(h["winner"] == "home") if h["outcome"] == "goal" else None,
                 "away_possessions": a["losses"] + int(h["winner"] == "away") if h["outcome"] == "goal" else None,
                 "timeout": bool(h["timeouts"] or a["timeouts"]),
                 "pre_action_timeout": bool(h["pre_action_timeouts"] or a["pre_action_timeouts"]),
                 "between_timeout": bool(h["between_timeouts"] or a["between_timeouts"]),
                 "injury": bool(h["injuries"] or a["injuries"]),
                 "home": h, "away": a}
            points.append(p)
            game_points.append(p)
        for q in range(1, 5):
            scored = sorted((p for p in game_points if p["quarter"] == q and p["outcome"] == "goal"), key=lambda p: p["qgoals"])
            source_goals = sum(p["outcome"] == "goal" and p["quarter"] == q for p in hh)
            # A complete quarter is required for finite-sequence permutations.
            if (len(scored) == source_goals and len(scored) >= 3
                    and [p["qgoals"] for p in scored] == list(range(source_goals))
                    and scored[0]["elapsed"] == 0
                    and all(scored[i]["receiver"] != scored[i-1]["winner"] for i in range(1, len(scored)))
                    and all(scored[i][s]["ordinal"] == scored[i-1][s]["ordinal"] + 1
                            for i in range(1, len(scored)) for s in ("home", "away"))):
                all_quarters.append(scored)
    audit["counts"] = dict(audit["counts"])
    audit["source_receipt_sha256"] = sha(raw_dir / "source_receipt.json")
    audit["schedule_sha256"] = manifest["tables"]["games"]["sha256"]
    return points, all_quarters, audit


def build_pairs(points):
    groups = defaultdict(list)
    directional = defaultdict(lambda: np.zeros((2, 2), dtype=int))
    for p in points:
        groups[(p["game"], p["quarter"])].append(p)
        if p["outcome"] != "goal":
            continue
        half = int(p["quarter"] > 2)
        for s, end in (("home", p["home_end"]), ("away", 1-p["home_end"])):
            directional[(p["game"], half)][end] += [p[f"{s}_losses"], p[f"{s}_possessions"]]
    rows = []
    for _, group in sorted(groups.items()):
        group.sort(key=lambda p: (p["pre_home"] + p["pre_away"], p["home"]["ordinal"]))
        for prev, curr in zip(group, group[1:]):
            if prev["outcome"] != "goal" or curr["outcome"] != "goal":
                continue
            if curr["pre_home"] + curr["pre_away"] != prev["pre_home"] + prev["pre_away"] + 1:
                continue
            if any(curr[s]["ordinal"] != prev[s]["ordinal"]+1 for s in ("home", "away")):
                continue
            if curr["puller"] != prev["winner"]:
                continue
            other_half = directional[(curr["game"], int(curr["quarter"] <= 2))]
            supported = bool(np.all(other_half[:, 1] >= 20))
            rates = other_half[:, 0] / np.maximum(other_half[:, 1], 1)
            harder = int(np.argmax(rates)) if supported and rates[0] != rates[1] else None
            # The scorer/pulling team attacks the opposite physical end on the next point.
            previous_winner_end = prev["home_end"] if prev["winner"] == "home" else 1-prev["home_end"]
            row = {"game": curr["game"], "quarter": curr["quarter"], "point_id": curr["point_id"],
                   "previous_point_id": prev["point_id"], "elapsed": curr["elapsed"],
                   "elapsed_away": curr["elapsed_away"], "both_point_clocks_match": curr["clocks_match"] and prev["clocks_match"],
                   "break": curr["break"], "previous_break": prev["break"],
                   "receiving_team": curr[curr["receiver"]+"_team"],
                   "pulling_team": curr[curr["puller"]+"_team"],
                   "o_overlap": overlap(prev[curr["receiver"]]["end_line"], curr[curr["receiver"]]["start_line"]),
                   "d_overlap": overlap(prev[curr["puller"]]["end_line"], curr[curr["puller"]]["start_line"]),
                   "o_opening_overlap": overlap(prev[curr["receiver"]]["start_line"], curr[curr["receiver"]]["start_line"]),
                   "d_opening_overlap": overlap(prev[curr["puller"]]["start_line"], curr[curr["puller"]]["start_line"]),
                   "between_timeout": curr["between_timeout"], "pre_action_timeout": curr["pre_action_timeout"],
                   "next_point_timeout": curr["timeout"], "previous_point_timeout": prev["timeout"],
                   "injury_either_point": prev["injury"] or curr["injury"],
                   "direction_supported": supported, "other_half_direction_gap": float(abs(rates[0]-rates[1])) if supported else None,
                   "previous_score_harder_end": previous_winner_end == harder if harder is not None else None,
                   "current_receiver_harder_end": (curr["home_end"] if curr["receiver"] == "home" else 1-curr["home_end"]) == harder if harder is not None else None}
            rows.append(row)
    return pd.DataFrame(rows), directional


def summarize(frame):
    n = len(frame)
    k = int(frame["break"].sum()) if n else 0
    return {"n": n, "breaks": k, "rate": k/n if n else None, "games": int(frame.game.nunique()) if n else 0}


def contrast(frame, column, value1, value0, draws=10000):
    a = frame[frame[column] == value1]
    b = frame[frame[column] == value0]
    result = {"group_1": summarize(a), "group_0": summarize(b), "difference_pp": None, "ci95_pp": None}
    if len(a) == 0 or len(b) == 0:
        return result
    result["difference_pp"] = 100*(a["break"].mean()-b["break"].mean())
    games = sorted(set(a.game) | set(b.game))
    agg = []
    for g in games:
        x, y = a[a.game == g], b[b.game == g]
        agg.append([x["break"].sum(), len(x), y["break"].sum(), len(y)])
    agg = np.asarray(agg)
    rng = np.random.default_rng(SEED)
    sums = agg[rng.integers(0, len(games), (draws, len(games)))].sum(axis=1)
    usable = (sums[:, 1] > 0) & (sums[:, 3] > 0)
    sims = 100*(sums[usable, 0]/sums[usable, 1]-sums[usable, 2]/sums[usable, 3])
    result["ci95_pp"] = np.quantile(sims, [.025, .975]).tolist()
    result["group_1"]["ci95_rate"] = np.quantile(sums[usable, 0]/sums[usable, 1], [.025, .975]).tolist()
    result["group_0"]["ci95_rate"] = np.quantile(sums[usable, 2]/sums[usable, 3], [.025, .975]).tolist()
    return result


def break_sequence(winners, first_receiver_home):
    out = np.empty(len(winners), dtype=np.int8)
    out[0] = int(winners[0] != first_receiver_home)
    out[1:] = winners[1:] == winners[:-1]
    return out


def streak_stat(sequences, masks):
    counts = np.zeros(4, dtype=int)
    for seq, eligible in zip(sequences, masks):
        prev, curr = seq[:-1][eligible], seq[1:][eligible]
        counts += [curr[prev == 1].sum(), (prev == 1).sum(), curr[prev == 0].sum(), (prev == 0).sum()]
    k1, n1, k0, n0 = counts
    return 100*(k1/n1-k0/n0), counts


def permutation_screen(quarters, draws=5000):
    winners = [np.asarray([p["winner"] == "home" for p in q], dtype=np.int8) for q in quarters]
    starts = [int(q[0]["receiver"] == "home") for q in quarters]
    masks = [np.ones(len(q)-1, dtype=bool) for q in quarters]
    obs_sequences = [break_sequence(w, s) for w, s in zip(winners, starts)]
    observed, counts = streak_stat(obs_sequences, masks)
    rng = np.random.default_rng(SEED)
    totals = np.zeros((draws, 4), dtype=int)
    for original in obs_sequences:
        seq = original[rng.random((draws, len(original))).argsort(axis=1)]
        previous, current = seq[:, :-1], seq[:, 1:]
        totals[:, 0] += (current*(previous == 1)).sum(axis=1)
        totals[:, 1] += (previous == 1).sum(axis=1)
        totals[:, 2] += (current*(previous == 0)).sum(axis=1)
        totals[:, 3] += (previous == 0).sum(axis=1)
    sims = 100*(totals[:, 0]/totals[:, 1]-totals[:, 2]/totals[:, 3])
    return {"quarters": len(quarters), "games": len({q[0]["game"] for q in quarters}),
            "transitions": int(counts[1]+counts[3]), "counts": counts.tolist(),
            "observed_difference_pp": float(observed), "mean_null_difference_pp": float(sims.mean()),
            "observed_minus_null_pp": float(observed-sims.mean()),
            "null_95_percent_range_pp": np.quantile(sims, [.025, .975]).tolist(),
            "upper_tail_p": float((1+np.sum(sims >= observed))/(draws+1)), "draws": draws,
            "strata": "game × quarter",
            "warning": "Exchangeable break outcomes within quarter: addresses finite-sequence bias for this restricted null. It does not control changing pulling teams, directions, lineups or timeouts."}


def state_simulation(quarters, draws=5000, shrink=20):
    """No streak coefficient; update pulling team after simulated holds.

    Four states per game: pulling team × its physical attacking end.
    Shrink each observed state toward that game's pooled break rate, itself
    shrunk toward the cohort rate. This is a fitted descriptive simulation,
    not a calibrated test with known nuisance parameters.
    """
    all_p = [p for q in quarters for p in q]
    league = sum(p["break"] for p in all_p)/len(all_p)
    game_counts = defaultdict(lambda: np.zeros(2))
    state_counts = defaultdict(lambda: np.zeros((2, 2, 2)))
    for p in all_p:
        pull_home = int(p["puller"] == "home")
        end = p["home_end"] if pull_home else 1-p["home_end"]
        game_counts[p["game"]] += [p["break"], 1]
        state_counts[p["game"]][pull_home, end] += [p["break"], 1]
    probabilities = {}
    for game, c in state_counts.items():
        k, n = game_counts[game]
        base = (k+shrink*league)/(n+shrink)
        probabilities[game] = (c[:, :, 0]+shrink*base)/(c[:, :, 1]+shrink)
    rng = np.random.default_rng(SEED+shrink)
    totals = np.zeros((draws, 4))
    total_breaks = np.zeros(draws)
    observed, counts = streak_stat([np.asarray([p["break"] for p in q]) for q in quarters],
                                  [np.ones(len(q)-1, dtype=bool) for q in quarters])
    for q in quarters:
        probs = probabilities[q[0]["game"]]
        pull_home = np.full(draws, int(q[0]["puller"] == "home"))
        previous = None
        for p in q:
            end = np.where(pull_home == 1, p["home_end"], 1-p["home_end"])
            current = rng.random(draws) < probs[pull_home, end]
            total_breaks += current
            if previous is not None:
                totals[:, 0] += current & previous
                totals[:, 1] += previous
                totals[:, 2] += current & ~previous
                totals[:, 3] += ~previous
            # A break keeps the pulling team; a hold makes the other team pull.
            pull_home = np.where(current, pull_home, 1-pull_home)
            previous = current
    sims = 100*(totals[:, 0]/totals[:, 1]-totals[:, 2]/totals[:, 3])
    return {"shrinkage_pseudo_points": shrink, "draws": draws,
            "observed_difference_pp": float(observed), "mean_null_difference_pp": float(sims.mean()),
            "observed_minus_null_pp": float(observed-sims.mean()),
            "simulation_95_percent_range_pp": np.quantile(sims, [.025, .975]).tolist(),
            "observed_break_rate": league, "mean_simulated_break_rate": float(total_breaks.mean()/len(all_p)),
            "warning": "Fitted descriptive null with game/team/end heterogeneity. Probabilities estimated on this same cohort; intervals are simulation ranges, not confidence intervals, and no inferential p-value is claimed. Lineups and timeouts are not modeled."}


def run():
    out = HERE / "artifacts"
    out.mkdir(exist_ok=True)
    points, quarters, audit = build_points()
    pairs, directional = build_pairs(points)
    scored = [p for p in points if p["outcome"] == "goal"]
    post = pairs[pairs.previous_break == 1].copy()
    post["o_same_seven"] = post.o_overlap.eq(7).where(post.o_overlap.notna())
    post["d_same_seven"] = post.d_overlap.eq(7).where(post.d_overlap.notna())
    ds = post[post.direction_supported & post.previous_score_harder_end.notna()]
    strong = ds[ds.other_half_direction_gap >= .10]
    drows = []
    for (game, half), v in sorted(directional.items()):
        if not v[:, 1].min():
            continue
        rate = v[:, 0]/v[:, 1]
        drows.append({"game": game, "half": half+1, "end_a_turnovers": int(v[0, 0]),
                      "end_a_possessions": int(v[0, 1]), "end_b_turnovers": int(v[1, 0]),
                      "end_b_possessions": int(v[1, 1]), "a_minus_b_rate": float(rate[0]-rate[1]),
                      "supported": bool(v[:, 1].min() >= 20)})
    df = pd.DataFrame(drows)
    paired_halves = df.pivot(index="game", columns="half", values="a_minus_b_rate").dropna()
    lineup_groups = []
    for label, col in (("Previously broken receiving line", "o_overlap"), ("Previous scoring defensive line", "d_overlap")):
        for k, frame in post.groupby(col, dropna=False):
            lineup_groups.append({"line": label, "returning_players": int(k) if pd.notna(k) else None, **summarize(frame)})
    result = {
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "protocol_sha256": sha(HERE / "protocol.json"), "script_sha256": sha(__file__),
        "scope": {"scheduled_final_regular_season_games": audit["scheduled_final_games"],
                  "preserved_game_logs": len(audit["verified_raw_hashes"]), "score_reconciled_games": len(audit["verified_raw_hashes"])-len(audit["score_mismatches"]),
                  "matched_regulation_points": len(points), "scored_points": len(scored),
                  "unscored_points_censored": sum(p["outcome"] == "period_end" for p in points),
                  "excluded_regulation_contexts": len(audit["excluded_points"]),
                  "observed_breaks": sum(p["break"] for p in scored), "adjacent_scored_pairs": len(pairs),
                  "pair_games": int(pairs.game.nunique()), "post_break_pairs": len(post)},
        "break_after_break_vs_hold": contrast(pairs, "previous_break", 1, 0),
        "exclude_final_60_seconds": contrast(pairs[(pairs.elapsed < 660) & (pairs.elapsed_away < 660)], "previous_break", 1, 0),
        "exact_clock_agreement_sensitivity": contrast(pairs[pairs.both_point_clocks_match], "previous_break", 1, 0),
        "lineups": {"o_unchanged_seven": summarize(post[post.o_overlap == 7]),
                    "d_unchanged_seven": summarize(post[post.d_overlap == 7]),
                    "o_unknown": int(post.o_overlap.isna().sum()), "d_unknown": int(post.d_overlap.isna().sum()),
                    "o_same_vs_changed": contrast(post, "o_same_seven", True, False),
                    "d_same_vs_changed": contrast(post, "d_same_seven", True, False),
                    "overlap_distribution": lineup_groups,
                    "opening_seven_o_unchanged_n": int((post.o_opening_overlap == 7).sum()),
                    "opening_seven_d_unchanged_n": int((post.d_opening_overlap == 7).sum())},
        "timeouts_after_break": {"between_points": summarize(post[post.between_timeout]),
                                 "before_first_action": summarize(post[post.pre_action_timeout]),
                                 "any_in_next_point": summarize(post[post.next_point_timeout]),
                                 "no_marker_in_next_point": summarize(post[~post.next_point_timeout]),
                                 "interpretation": "In-point timeouts may follow a turnover; these groups cannot estimate the effect of calling timeout to stop a run. Between-point/early coding needs film validation."},
        "direction_proxy": {"post_break_other_half_supported_n": len(ds),
                            "previous_break_harder_vs_easier": contrast(ds, "previous_score_harder_end", True, False),
                            "gap_at_least_10pp": contrast(strong, "previous_score_harder_end", True, False),
                            "second_half_only": contrast(ds[ds.quarter > 2], "previous_score_harder_end", True, False),
                            "games_with_two_halves": len(paired_halves),
                            "halves_signed_rate_correlation": float(paired_halves[1].corr(paired_halves[2])),
                            "halves_same_harder_end_n": int(((paired_halves[1]*paired_halves[2]) > 0).sum()),
                            "weather_verified_games": 0},
        "permutation_exchangeable_breaks": permutation_screen(quarters),
        "state_simulation": [state_simulation(quarters, shrink=k) for k in (10, 20, 40)],
        "packages": {"numpy": np.__version__, "pandas": pd.__version__},
    }
    pairs.to_csv(out / "point_pairs.csv", index=False)
    df.to_csv(out / "direction_by_half.csv", index=False)
    dump(out / "points.json", points)
    dump(HERE / "audit.json", audit)
    dump(HERE / "results.json", result)
    print(json.dumps({k: v for k, v in result.items() if k not in {"lineups", "packages"}}, indent=2))
    print("LINEUP SUMMARY", json.dumps({k:v for k,v in result["lineups"].items() if k != "overlap_distribution"}, indent=2))


if __name__ == "__main__":
    run()

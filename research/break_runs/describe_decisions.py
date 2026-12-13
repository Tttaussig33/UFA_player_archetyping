"""Descriptive coaching follow-up to the December 7 call. No model fitting.

Writes new research outputs; preserves the original pilot results.
"""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from analyze import HERE, RAW, SOURCE, build_points, build_pairs, dump, overlap, sha

SEED = 20261207
THROWS = {18, 19, 20, 22, 23}
HISTORICAL = HERE / "artifacts/historical_raw"


def run_stages(points, pairs):
    """Unknown histories stay unknown after a gap, until a hold resets them."""
    previous = dict(zip(pairs.point_id, pairs.previous_point_id))
    after, stages = {}, {}
    for p in sorted(points, key=lambda p: (p["game"], p["quarter"], p["qgoals"])):
        if p["outcome"] != "goal":
            continue
        pid = p["point_id"]
        if p["qgoals"] == 0:
            k = 0
        elif pid in previous:
            k = after.get(previous[pid])
        else:
            k = None
        stages[pid] = k
        after[pid] = 0 if not p["break"] else (k + 1 if k is not None else None)
    return stages


def substitutions(previous, current):
    k = overlap(previous, current)
    return 7-k if k is not None else None


def sub_group(n):
    if pd.isna(n):
        return "Unknown"
    return "0" if n == 0 else "1-2" if n <= 2 else "3-6" if n <= 6 else "7"


def bucket(value, cutoffs, labels):
    if pd.isna(value):
        return "Unknown"
    return labels[sum(value > cutoff for cutoff in cutoffs)]


def valid_duration(prev, curr):
    h = curr["elapsed"]-prev["elapsed"]
    a = curr["elapsed_away"]-prev["elapsed_away"]
    return h if h == a and 0 <= h <= 720 else None


def role(own, total):
    if total < 20:
        return "unknown"
    share = own/total
    return "defense" if share <= .30 else "offense" if share >= .70 else "mixed"


def load_inputs(include_historical=False):
    points, _, pilot_audit = build_points()
    audits = {"2026": pilot_audit}
    locations = {g: RAW for g in pilot_audit["verified_raw_hashes"]}
    if include_historical and (HISTORICAL / "source_receipt.json").exists():
        for year in range(2021, 2026):
            older, _, audit = build_points((year,), HISTORICAL)
            points.extend(older)
            audits[str(year)] = audit
            locations.update({g: HISTORICAL for g in audit["verified_raw_hashes"]})
    return points, audits, locations


def make_rows(points, pairs, locations):
    pmap = {p["point_id"]: p for p in points}
    pairmap = {r["point_id"]: r for r in pairs.to_dict("records")}
    stages = run_stages(points, pairs)
    counts, by_game = defaultdict(Counter), defaultdict(Counter)
    for p in points:
        year = p["game"][:4]
        for side in ("home", "away"):
            for player in p[side]["start_line"] or []:
                key = (year, p[side+"_team"], player)
                counts[key]["all"] += 1
                counts[key]["o"] += int(p["receiver"] == side)
                by_game[(p["game"], *key)]["all"] += 1
                by_game[(p["game"], *key)]["o"] += int(p["receiver"] == side)
    raw, used_d_sevens, rows = {}, defaultdict(set), []
    for p in sorted(points, key=lambda p: (p["game"], p["quarter"], p["qgoals"])):
        gid = p["game"]
        if gid not in raw:
            raw = {gid: json.loads((locations[gid] / f"{gid}.json").read_text())["data"]}
        if p["outcome"] != "goal":
            continue
        side, opp = p["receiver"], p["puller"]
        team, opponent = p[side+"_team"], p[opp+"_team"]
        pair = pairmap.get(p["point_id"])
        prev = pmap[pair["previous_point_id"]] if pair else None
        k = stages[p["point_id"]]
        post = k is not None and k > 0
        line = p[side]["start_line"]
        previous_line = prev[side]["end_line"] if prev and post else None
        role_counts, added_roles = Counter(), Counter()
        for player in line or []:
            key = (gid[:4], team, player)
            history = counts[key] - by_game[(gid, *key)]
            label = role(history["o"], history["all"])
            role_counts[label] += 1
            if previous_line is not None and player not in previous_line:
                added_roles[label] += 1
        row = {"game": gid, "season": int(gid[:4]), "quarter": p["quarter"],
               "point_id": p["point_id"], "previous_point_id": prev["point_id"] if prev else None,
               "receiving_team": team, "pulling_team": opponent, "prior_breaks": k,
               "break": p["break"], "quarter_opener": p["qgoals"] == 0,
               "current_timeout": p["timeout"] or p["between_timeout"],
               "previous_timeout": bool(prev and (prev["timeout"] or prev["between_timeout"])),
               "injury_either_point": p["injury"] or bool(prev and prev["injury"]),
               "o_substitutions": substitutions(previous_line, line),
               "o_opening_substitutions": substitutions(prev[side]["start_line"], line) if prev and post else None,
               "d_substitutions": substitutions(prev[opp]["end_line"], p[opp]["start_line"]) if prev and post else None,
               "prior_point_seconds": valid_duration(prev, p) if prev else None,
               "prior_own_throws": None, "prior_opponent_throws": None,
               "prior_total_throws": None, "prior_possessions": None, "prior_turnovers": None,
               "d_leaning_players": role_counts["defense"] if line else None,
               "role_unknown_players": role_counts["unknown"] if line else None,
               "added_d_leaning_players": added_roles["defense"] if previous_line and line else None,
               "added_role_unknown_players": added_roles["unknown"] if previous_line and line else None,
               "previously_used_defensive_seven": (tuple(line) in used_d_sevens[(gid, team)]) if line else None,
               "elapsed": p["elapsed"], "elapsed_away": p["elapsed_away"],
               "score_margin_receiving": (p["pre_home"]-p["pre_away"]) * (1 if side == "home" else -1)}
        if prev:
            for which, label in ((side, "own"), (opp, "opponent")):
                z = prev[which]
                events = raw[gid][which+"Events"][z["start_idx"]:z["end_idx"]+1]
                row[f"prior_{label}_throws"] = sum(e["type"] in THROWS for e in events)
            row["prior_total_throws"] = row["prior_own_throws"] + row["prior_opponent_throws"]
            row["prior_possessions"] = prev["home_possessions"] + prev["away_possessions"]
            row["prior_turnovers"] = prev["home_losses"] + prev["away_losses"]
        row["no_timeout_pair"] = not row["current_timeout"] and not row["previous_timeout"]
        row["sub_group"] = sub_group(row["o_substitutions"])
        for field, cutoffs, labels in [
            ("prior_total_throws", [10, 20], ["0-10", "11-20", "21+"]),
            ("prior_possessions", [2, 4], ["1-2", "3-4", "5+"]),
            ("prior_point_seconds", [30, 60, 120], ["0-30", "31-60", "61-120", "121+"]),
        ]:
            row[field+"_band"] = bucket(row[field], cutoffs, labels)
        rows.append(row)
        dline = p[opp]["start_line"]
        if dline:
            used_d_sevens[(gid, opponent)].add(tuple(dline))
    return pd.DataFrame(rows)


def describe(df):
    known = df.o_substitutions.dropna()
    return {"n": len(df), "games": int(df.game.nunique()), "breaks": int(df["break"].sum()),
            "broken_rate": float(df["break"].mean()) if len(df) else None,
            "hold_rate": float(1-df["break"].mean()) if len(df) else None,
            "lineup_known_n": len(known), "mean_substitutions": float(known.mean()) if len(known) else None,
            "same_seven_n": int((known == 0).sum()), "all_seven_changed_n": int((known == 7).sum()),
            "same_seven_rate": float((known == 0).mean()) if len(known) else None}


def grouped(df, fields):
    result = []
    for keys, frame in df.groupby(fields, dropna=False, sort=True):
        if not isinstance(keys, tuple):
            keys = (keys,)
        key_dict = {k: (None if pd.isna(v) else int(v) if isinstance(v, (np.integer, int)) else v)
                    for k, v in zip(fields, keys)}
        result.append({**key_dict, **describe(frame)})
    return result


def bootstrap_stages(df, draws=5000):
    df = df[df.prior_breaks.notna()]
    games, stages = sorted(df.game.unique()), sorted(df.prior_breaks.unique())
    arr = np.zeros((len(games), len(stages), 2), dtype=float)
    gi, ki = {v:i for i,v in enumerate(games)}, {v:i for i,v in enumerate(stages)}
    for (g,k), z in df.groupby(["game", "prior_breaks"]):
        arr[gi[g],ki[k]] = [z["break"].sum(),len(z)]
    rng = np.random.default_rng(SEED)
    # Reuse draws across stages so their differences preserve dependence.
    simulations = []
    for start in range(0,draws,100):
        samples = arr[rng.integers(0,len(games),(min(100,draws-start),len(games)))].sum(axis=1)
        simulations.append(np.divide(samples[:,:,0],samples[:,:,1],out=np.full(samples.shape[:2],np.nan),where=samples[:,:,1]>0))
    rates = np.concatenate(simulations)
    rows = []
    for k in stages:
        z = df[df.prior_breaks == k]
        rows.append({"prior_breaks": int(k), **describe(z), "ci95_rate": np.nanquantile(rates[:,ki[k]],[.025,.975]).tolist()})
    contrasts = []
    for a,b in [(1,0),(2,1),(3,2)]:
        if a in ki and b in ki:
            diff = 100*(rates[:,ki[a]]-rates[:,ki[b]])
            contrasts.append({"stages": [a,b], "difference_pp":100*(df[df.prior_breaks==a]["break"].mean()-df[df.prior_breaks==b]["break"].mean()),
                              "ci95_pp":np.nanquantile(diff,[.025,.975]).tolist()})
    return rows, contrasts


def baselines(frame):
    base = frame[~frame.current_timeout]
    team = base.groupby(["season","receiving_team"])["break"].agg(["sum","count"])
    game = base.groupby(["game","receiving_team"])["break"].agg(["sum","count"])
    opponent = base.groupby(["season","pulling_team"])["break"].agg(["sum","count"])
    oppgame = base.groupby(["game","pulling_team"])["break"].agg(["sum","count"])
    values, opp_values = [], []
    for r in frame.itertuples():
        def other(all_rows, game_rows, who):
            if (r.season,who) not in all_rows.index:
                return None
            a = all_rows.loc[(r.season,who)]
            b = game_rows.loc[(r.game,who)] if (r.game,who) in game_rows.index else {"sum":0,"count":0}
            n = a["count"]-b["count"]
            return (a["sum"]-b["sum"])/n if n else None
        values.append(other(team,game,r.receiving_team))
        opp_values.append(other(opponent,oppgame,r.pulling_team))
    frame["team_other_game_broken_rate"] = values
    frame["opponent_other_game_break_rate"] = opp_values
    return frame


def make_results(frame, audits):
    main = frame[frame.no_timeout_pair & frame.prior_breaks.notna()].copy()
    post = main[main.prior_breaks > 0].copy()
    stage_rows, contrasts = bootstrap_stages(main)
    for r in stage_rows:
        subset = main[main.prior_breaks == r["prior_breaks"]]
        r["mean_team_other_game_broken_rate"] = float(subset.team_other_game_broken_rate.mean())
        r["mean_opponent_other_game_break_rate"] = float(subset.opponent_other_game_break_rate.mean())
    team_rows = []
    for (season, team), z in frame[~frame.current_timeout].groupby(["season","receiving_team"]):
        p = post[(post.season == season)&(post.receiving_team == team)]
        team_rows.append({"season":int(season),"team":team,"baseline":describe(z),"post_break":describe(p)})
    associations = []
    for field in ["prior_own_throws","prior_opponent_throws","prior_total_throws","prior_possessions","prior_point_seconds"]:
        z = post[[field,"o_substitutions"]].dropna()
        associations.append({"workload":field,"n":len(z),"spearman_rho":float(z[field].rank().corr(z.o_substitutions.rank())) if len(z)>2 else None})
    for col, unknown in [("added_d_leaning_players", "added_role_unknown_players"),
                         ("d_leaning_players", "role_unknown_players")]:
        post[col+"_group"] = ["Unknown" if pd.isna(v) or pd.isna(u) or u > 0 else str(int(v))
                              for v,u in zip(post[col],post[unknown])]
    post["defense_majority_proxy"] = ["Yes" if pd.notna(v) and v >= 4 else
                                      "Unknown" if pd.isna(v) or pd.isna(u) or u > 0 else "No"
                                      for v,u in zip(post.d_leaning_players,post.role_unknown_players)]
    result = {
      "date":"2026-12-07", "protocol_sha256":sha(HERE/"descriptive_protocol.json"),"script_sha256":sha(__file__),
      "scope":{"seasons":sorted(int(y) for y in audits),"audited_games":int(frame.game.nunique()),"scored_points":len(frame),
               "known_run_stage_points":int(frame.prior_breaks.notna().sum()),"unknown_run_stage_points":int(frame.prior_breaks.isna().sum()),
               "no_timeout_known_stage_points":len(main),"post_break_no_timeout_n":len(post),
               "timeout_excluded_known_stage_points":int((frame.prior_breaks.notna()&~frame.no_timeout_pair).sum())},
      "stages_no_timeout":stage_rows,"adjacent_stage_contrasts":contrasts,
      "stages_inclusive":grouped(frame[frame.prior_breaks.notna()],["prior_breaks"]),
      "stages_no_timeout_no_injury":grouped(main[~main.injury_either_point],["prior_breaks"]),
      "stages_no_timeout_before_final_minute":grouped(main[(main.elapsed<660)&(main.elapsed_away<660)],["prior_breaks"]),
      "stages_by_season":grouped(main,["season","prior_breaks"]),
      "substitutions_by_stage":grouped(post,["prior_breaks","sub_group"]),
      "exact_substitutions_by_stage":grouped(post,["prior_breaks","o_substitutions"]),
      "defensive_substitutions_by_stage":grouped(post,["prior_breaks","d_substitutions"]),
      "team_baselines_and_choices":team_rows,
      "team_stage_substitutions":grouped(post,["season","receiving_team","prior_breaks","sub_group"]),
      "workload_associations":associations,
      "workload_tables":{field:grouped(post,[field+"_band","sub_group"]) for field in ["prior_total_throws","prior_possessions","prior_point_seconds"]},
      "workload_stage_tables":{field:grouped(post,["prior_breaks",field+"_band","sub_group"]) for field in ["prior_total_throws","prior_possessions","prior_point_seconds"]},
      "role_proxy_tables":{col:grouped(post,["prior_breaks",col+"_group"]) for col in ["added_d_leaning_players","d_leaning_players"]},
      "previously_seen_defensive_seven":grouped(post,["prior_breaks","previously_used_defensive_seven"]),
      "defense_majority_proxy":grouped(post,["prior_breaks","defense_majority_proxy"]),
      "quality":{"post_break_unknown_o_lineups":int(post.o_substitutions.isna().sum()),
                 "post_break_unknown_clock_duration":int(post.prior_point_seconds.isna().sum()),
                 "opening_closing_lineup_disagreements":int(((post.o_substitutions!=post.o_opening_substitutions)&post.o_substitutions.notna()&post.o_opening_substitutions.notna()).sum()),
                 "post_break_points_with_any_unclassified_role":int((post.role_unknown_players>0).sum()),
                 "post_break_unknown_d_lineups":int(post.d_substitutions.isna().sum())},
      "interpretation":"Descriptive, exploratory and unadjusted. Run-stage cohorts and lineup groups differ in team/opponent, direction, workload, score and selection. No substitution or momentum effect is established."
    }
    return result


def main():
    points, audits, locations = load_inputs()
    pairs, _ = build_pairs(points)
    frame = baselines(make_rows(points,pairs,locations))
    result = make_results(frame,audits)
    frame.to_csv(HERE/"artifacts/research_decision_points.csv",index=False)
    dump(HERE/"descriptive_results.json",result)
    dump(HERE/"descriptive_audit.json",audits)
    print(json.dumps({k:result[k] for k in ["scope","stages_no_timeout","adjacent_stage_contrasts","quality","workload_associations"]},indent=2))


if __name__ == "__main__":
    main()

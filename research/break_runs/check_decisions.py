"""Reconcile saved decision rows to raw goal histories and lineup markers."""
import json
from collections import defaultdict

import pandas as pd

from analyze import HERE, RAW, sha

rows = pd.read_csv(HERE / "artifacts/research_decision_points.csv")
points = {p["point_id"]: p for p in json.loads((HERE/"artifacts/points.json").read_text())}
assert len(rows.point_id.unique()) == len(rows)
if set(rows.season) != {2026}:
    raise RuntimeError("Extend this independent raw-history check before claiming historical validation.")
raws, source_stages = {}, {}
for game in rows.game.unique():
    raw = json.loads((RAW/f"{game}.json").read_text())["data"]
    raws[game] = raw
    for side in ["home", "away"]:
        quarter, sh, sa, streak, start = 1, 0, 0, 0, None
        for event in raw[side+"Events"]:
            typ = event["type"]
            if typ in [1,2]:
                start = typ
            if typ in [12,19,15,23]:
                pid = f"{game}|Q{quarter}|{sh}-{sa}"
                source_stages[(pid,side)] = streak
                own = typ in [12,19]
                is_break = (start == 1 and own) or (start == 2 and not own)
                streak = streak + 1 if is_break else 0
                winner_home = (side == "home") == own
                sh += winner_home
                sa += not winner_home
                start = None
            elif typ in [28,29,30,31,32,33]:
                quarter = typ-26
                streak = 0
                start = None

known_stages, lineup_checks, throw_checks = 0, 0, 0
for r in rows.to_dict("records"):
    p = points[r["point_id"]]
    assert r["break"] == p["break"]
    if pd.notna(r["prior_breaks"]):
        for side in ["home", "away"]:
            assert r["prior_breaks"] == source_stages[(r["point_id"],side)], (r["point_id"],side,r["prior_breaks"],source_stages[(r["point_id"],side)])
        known_stages += 1
    if pd.notna(r["previous_point_id"]):
        prev = points[r["previous_point_id"]]
        assert prev["quarter"] == p["quarter"]
        assert prev["qgoals"]+1 == p["qgoals"]
        assert p["receiver"] != prev["winner"]
        actual_throws = []
        for side in [p["receiver"],p["puller"]]:
            z=prev[side]
            events=raws[p["game"]][side+"Events"][z["start_idx"]:z["end_idx"]+1]
            actual_throws.append(sum(e["type"] in [18,19,20,22,23] for e in events))
        assert r["prior_own_throws"] == actual_throws[0]
        assert r["prior_opponent_throws"] == actual_throws[1]
        throw_checks += 1
        if pd.notna(r["o_substitutions"]):
            side=p["receiver"]
            stream=raws[p["game"]][side+"Events"]
            segment=stream[prev[side]["start_idx"]:prev[side]["end_idx"]+1]
            closing=next(e["line"] for e in reversed(segment) if e["type"] in [1,2,3,5,25])
            opening=stream[p[side]["start_idx"]]["line"]
            assert r["o_substitutions"] == len(set(opening)-set(closing))
            lineup_checks += 1
        assert r["no_timeout_pair"] == (not (p["timeout"] or p["between_timeout"] or prev["timeout"] or prev["between_timeout"]))
    else:
        assert r["no_timeout_pair"] == (not (p["timeout"] or p["between_timeout"]))

result=json.loads((HERE/"descriptive_results.json").read_text())
assert sum(x["n"] for x in result["stages_no_timeout"]) == result["scope"]["no_timeout_known_stage_points"]
assert sum(x["n"] for x in result["substitutions_by_stage"]) == result["scope"]["post_break_no_timeout_n"]
assert result["protocol_sha256"] == sha(HERE/"descriptive_protocol.json")
verification={"date":"2026-12-07","saved_points":len(rows),"known_stages_reconciled_to_both_raw_goal_streams":known_stages,
              "raw_lineup_comparisons_reconciled":lineup_checks,"raw_previous_point_throw_counts_reconciled":throw_checks,
              "timeout_masks_checked":len(rows),"result_sha256":sha(HERE/"descriptive_results.json"),
              "script_sha256":sha(__file__),"limitations":["Raw lineup coding has not been validated against video.","No weather join or historical-season export was completed."]}
(HERE/"descriptive_verification.json").write_text(json.dumps(verification,indent=2)+"\n")
print(json.dumps(verification,indent=2))

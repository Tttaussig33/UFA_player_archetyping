"""Opening sevens on short clocks and sudden death. Run from the repository root.

Use .venv/bin/python -B research/late_clock_lineups/analyze_lineups.py
Only the outputs in this folder are written. No fresh network requests.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent
BR = OUT.parent / "break_runs"
sys.path.insert(0, str(BR))
from analyze import ENDS, LOSSES, RAW, SOURCE, parse_stream, seven, sha
from describe_decisions import HISTORICAL, THROWS, role

SEASONS = tuple(range(2021, 2027))
SIDES = ("home", "away")
ROLE = dict(offense="O", defense="D", mixed="mixed", unknown="unknown")
read = lambda p: json.loads(p.read_text())


def csvrows(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


manifest = read(SOURCE / "manifest.json")["tables"]
for n in ["games", "teams", "players", "throws", "blocks"]:
    assert sha(SOURCE / (n + ".csv")) == manifest[n]["sha256"]
games = {
    r["GameID"]: r
    for r in csvrows(SOURCE / "games.csv")
    if int(r["Year"]) in SEASONS and r["is_final"] == "true"
}
teamrows = sorted(
    (r for r in csvrows(SOURCE / "teams.csv") if int(r["Year"]) in SEASONS), key=lambda x: x["Year"]
)
names = {r["TeamID"]: r["FullName"] for r in teamrows}
players = {
    (r["Year"], r["TeamID"], r["PlayerID"]): r["full_name"] for r in csvrows(SOURCE / "players.csv")
}
teamof = lambda g, s: games[g][s.title() + "TeamID"]
points = read(BR / "artifacts/followup_points.json")
byid = {p["point_id"]: p for p in points}
assert len(byid) == len(points) == 35040
gp = defaultdict(list)
for p in points:
    gp[p["game"]].append(p)
assert len(gp) == 821
decpath = BR / "artifacts/followup_decision_points.csv"
assert (
    sha(decpath)
    == read(BR / "followup_audit.json")["decision_rows_sha256"]
    == read(BR / "followup_results.json")["decision_rows_sha256"]
)
decisions = csvrows(decpath)
rawpaths = {p.stem: p for d in (HISTORICAL, RAW) for p in d.glob("20*.json")}
receipts = {**read(RAW / "source_receipt.json"), **read(HISTORICAL / "source_receipt.json")}
review = Counter()
review["recorded_game_stream_pairs"] = len(rawpaths)
review["regulation_games"] = len(gp)
review["audited_regulation_points"] = len(points)
ot = []
rolehist = defaultdict(Counter)
usage = defaultdict(Counter)


# Store game- and season-level totals separately for leave-one-game-out counts.
def accumulate(history, g, t, metric, player):
    if player and player not in {"unknown", "none", "null"}:
        for scope in (g, g[:4]):
            history[scope, t, metric][player] += 1


def huck(e):
    # Same strict convention as the project's throwing study. Drops and turnovers
    # use the recorded endpoint. A recorded endpoint does not identify an intended target.
    if e["type"] not in THROWS:
        return False, False, False
    x, y = e.get("throwerX"), e.get("throwerY")
    dst = "receiver" if e["type"] in (18, 19, 20) else "turnover"
    u, v = e.get(dst + "X"), e.get(dst + "Y")
    if None in (x, y, u, v) or max(abs(x), abs(u)) > 26.671 or min(y, v) < 0 or max(y, v) > 120:
        return False, False, False
    h = math.hypot(u - x, v - y) > 40 and v - y > 30
    return h, h and v >= 100, True


def add_play(p, es):
    g = p["game"]
    sec = 720 - p["elapsed"]
    p["sec"] = sec if p["clocks_match"] else None
    p["event_ok"] = False
    # Keep unscored period-ending points and pulls with no completed throw.
    for s in SIDES:
        st = p[s]
        events = es[s][st["start_idx"] : st["end_idx"] + 1]
        start = events[0]
        t = p[s + "_team"]
        assert t == teamof(g, s) and start["type"] == (2 if s == p["receiver"] else 1)
        assert start["time"] == p["elapsed" if s == "home" else "elapsed_away"]
        if st["start_line"]:
            assert seven(start["line"]) == st["start_line"]
            for a in st["start_line"]:
                accumulate(rolehist, g, t, "start", a)
                if s == p["receiver"]:
                    accumulate(rolehist, g, t, "recv", a)
                if p["sec"] is not None and sec > 60:
                    accumulate(rolehist, g, t, "early", a)
                    if s == p["receiver"]:
                        accumulate(rolehist, g, t, "early_recv", a)
        if st["first_action"] is not None:
            p["event_ok"] = True
        st.update(
            huck=False,
            deep=False,
            deep_score=False,
            has_throw=False,
            has_xy=False,
            miss_xy=0,
            deep_attempts=[],
        )
        first = s == p["receiver"]
        for e in events[1:]:
            typ = e["type"]
            if typ in THROWS:
                h, deep, valid = huck(e)
                if first:
                    st["has_throw"] = True
                    st["has_xy"] |= valid
                    st["miss_xy"] += int(not valid)
                    st["huck"] |= h
                    if h:
                        st["deep_attempts"].append(e.get("thrower"))
                    st["deep"] |= deep
                    st["deep_score"] |= deep and typ == 19
                if p["sec"] is not None and sec > 60 and typ in {18, 19} and h:
                    accumulate(usage, g, t, "throw", e.get("thrower"))
                    accumulate(usage, g, t, "catch", e.get("receiver"))
            if typ in LOSSES or typ in {11, 12, 13, 14, 15, 19}:
                first = False
    p["both_lines"] = all(p[s]["start_line"] for s in SIDES)
    assert p["clocks_match"] == (p["elapsed"] == p["elapsed_away"])


def sudden_death(g, es):
    # Quarter labels in the throws export can be offset by duplicate end markers.
    # Require one tied opening point after the end of OT1 in both event streams.
    parsed = {s: parse_stream(es[s], s) for s in SIDES}
    qs = {s: [r for r in parsed[s][0] if r["quarter"] == 6] for s in SIDES}
    if not any(qs.values()):
        return
    a, b = qs["home"], qs["away"]
    assert len(a) == len(b) == 1, g
    h, v = a[0], b[0]
    score = [int(games[g][s.title() + "Score"]) for s in SIDES]
    assert parsed["home"][1] == parsed["away"][1] == score and abs(score[0] - score[1]) == 1
    assert h["pre_home"] == h["pre_away"] == v["pre_home"] == v["pre_away"] == min(score)
    assert (
        h["receives"] != v["receives"]
        and h["winner"] == v["winner"] == SIDES[score.index(max(score))]
    )
    assert h["losses"] == v["gains"] and v["losses"] == h["gains"]
    for s in SIDES:
        x = qs[s][0]
        row5 = next(r for r in parsed[s][0] if r["quarter"] == 5)
        assert row5["receives"] != x["receives"], g
        assert (
            x["start_line"]
            and not x["errors"]
            and x["outcome"] == "goal"
            and not x["pre_action_timeouts"]
        )
        assert es[s][x["start_idx"] - 1]["type"] == 32
        first_change = min([r["idx"] for r in x["timeouts"]] + [len(es[s])])
        assert all(i["idx"] > first_change for i in x["line_actor_conflicts"])
        if x["line_actor_conflicts"]:
            review["ot2_line_conflicts_after_timeout"] += 1
        for e in es[s][x["start_idx"] : first_change]:
            if e.get("puller") and e["puller"] != "unknown":
                assert e["puller"] in x["start_line"], g
        assert h["winner"] and x["end_idx"] > x["start_idx"]
    recv = "home" if h["receives"] else "away"
    ot.append(
        dict(
            game=g,
            home=h,
            away=v,
            receiver=recv,
            puller="away" if recv == "home" else "home",
            quarter=6,
            pre_home=min(score),
            pre_away=min(score),
            outcome="goal",
            winner=h["winner"],
            sec=None,
            timeout=bool(h["timeouts"] or v["timeouts"]),
            point_id=f"{g}|Q6|{min(score)}-{min(score)}",
            home_team=teamof(g, "home"),
            away_team=teamof(g, "away"),
        )
    )


for g, path in sorted(rawpaths.items()):
    assert sha(path) == receipts[g]["sha256"]
    raw = read(path)["data"]
    es = {s: raw[s + "Events"] for s in SIDES}
    if any(any(e["type"] in (32, 33) for e in events) for events in es.values()):
        sudden_death(g, es)
    if g in gp:
        for p in gp[g]:
            add_play(p, es)
print("Verified regulation and overtime starts", len(points), len(ot), flush=True)


# Independent sensitivity to period coding and opening personnel using the throws export.
def check_throws():
    cols = [
        "GameID",
        "game_quarter",
        "possession_num",
        "possession_throw",
        "is_home_team",
        "offensive_line",
        "defensive_line",
        "home_team_score",
        "away_team_score",
        "source_side",
        "source_side_idx",
        "source_event_type",
        "Thrower",
        "Receiver",
        "ThrowerX",
        "ThrowerY",
        "ReceiverX",
        "ReceiverY",
    ]
    a = pd.read_csv(SOURCE / "throws.csv", usecols=cols, low_memory=False)
    assert len(a) == manifest["throws"]["rows"]
    assert not a.duplicated(["GameID", "source_side", "source_side_idx"]).any()
    q6 = a[a.game_quarter == 6]
    q6games = set(q6.GameID)
    review["games_with_throws"] = a.GameID.nunique()
    review["throw_export_q6_candidates"] = len(q6games)
    assert set(games) - set(a.GameID) == {"2026-07-18-PIT-CHI"}
    assert q6games - {u["game"] for u in ot} == {"2023-07-15-LA-OAK"}
    extra = "2023-07-15-LA-OAK"
    streams = read(rawpaths[extra])["data"]
    assert [e["type"] for e in streams["awayEvents"] if e["type"] in ENDS] == [28, 29, 30, 30, 31, 32]
    assert all(
        not any(
            z["type"] in [1, 2] for z in x[next(i for i, e in enumerate(x) if e["type"] == 32) + 1 :]
        )
        for x in [streams["homeEvents"], streams["awayEvents"]]
    )
    for p in ot:
        opening = q6[(q6.GameID == p["game"]) & (q6.possession_num == 1) & (q6.possession_throw == 1)]
        assert len(opening) == 1, p["game"]
        r = opening.iloc[0]
        assert (
            r.is_home_team == (p["receiver"] == "home")
            and r.home_team_score == r.away_team_score == p["pre_home"]
        )
        for key, role0 in [("offensive_line", "receiver"), ("defensive_line", "puller")]:
            if isinstance(r[key], str) and len(set(r[key].split(","))) == 7:
                assert sorted(r[key].split(",")) == p[p[role0]]["start_line"]
                review["first_throw_lineup_matches"] += 1
            else:
                review["first_throw_lineup_unavailable"] += 1
    return a


throw_data = check_throws()
print("Coverage", review, flush=True)

from functools import lru_cache


@lru_cache(None)
def profile(g, t):
    def other(d, key):
        return d[g[:4], t, key] - d[g, t, key]

    n, o, early, er = [other(rolehist, k) for k in ["start", "recv", "early", "early_recv"]]

    def top(kind, k=3):
        z = other(usage, kind)
        if not z:
            return set()
        threshold = z.most_common(k)[-1][1]
        return {a for a in z if z[a] >= threshold}

    return n, o, early, er, top("throw"), top("catch"), top("throw", 1), top("catch", 1)


def band(s):
    if s <= 0:
        return "invalid"
    return "1-10" if s <= 10 else ("11-30" if s <= 30 else "31-60" if s <= 60 else "61+")


def lineup(p, s):
    g = p["game"]
    t = p[s + "_team"]
    a = p[s]["start_line"]
    n, o, en, eo, ht, hc, tt, tc = profile(g, t)
    assert len(a) == len(set(a)) == 7
    labels = [ROLE[role(o[i], n[i])] for i in a]
    k = Counter(labels)
    check = Counter(ROLE[role(eo[i], en[i])] for i in a)
    rz = s == p["receiver"]
    period = p["quarter"]
    universe = period == 6
    row = dict(
        game=g,
        season=int(g[:4]),
        point=p["point_id"],
        quarter=period,
        side="Receive" if rz else "Pull",
        team=t,
        opponent=p["away_team" if s == "home" else "home_team"],
        playoff=bool(games[g]["PlayoffRound"]),
        margin=(p["pre_home"] - p["pre_away"]) * (1 if s == "home" else -1),
        **{z: k[z] for z in ROLE.values()},
        early_O=check["O"],
        early_D=check["D"],
        binary_O=sum(2 * o[i] > n[i] and n[i] >= 20 for i in a),
        binary_D=sum(2 * o[i] < n[i] and n[i] >= 20 for i in a),
        any_timeout=p["timeout"],
        won=p["winner"] == s,
        no_goal=p["outcome"] != "goal",
        throwers=len(set(a) & ht),
        catchers=len(set(a) & hc),
        throw_pool=len(ht),
        catch_pool=len(hc),
        top_thrower=int(bool(set(a) & tt)),
        top_catcher=int(bool(set(a) & tc)),
        pair=int(any(i in ht and j in hc and i != j for i in a for j in a)),
        sec=p["sec"],
        band="Universe"
        if universe
        else band(p["sec"] if p["sec"] is not None else 720 - p["elapsed"]),
        exact=universe or p["sec"] is not None,
        scored_deep=p[s].get("deep_score", False),
        deep_end=p[s].get("deep", False),
        any_huck=p[s].get("huck", False),
        huck_count=len(p[s].get("deep_attempts", [])),
        leader_hucks=sum(a in tt for a in p[s].get("deep_attempts", [])),
        attempted=p[s].get("has_throw", False),
        missing_xy=p[s].get("miss_xy", 0),
    )
    row["crossover"] = row["D" if rz else "O"]
    row["no_crossover"] = int(row["crossover"] == 0)
    assert sum(row[z] for z in ROLE.values()) == 7
    return row


all_rows = []
for p in points:
    if not p["both_lines"] or not p["event_ok"]:
        continue
    if (
        band(720 - p["elapsed"]) != band(720 - p["elapsed_away"])
        or max(p["elapsed"], p["elapsed_away"]) >= 720
    ):
        continue
    for s in SIDES:
        all_rows.append(lineup(p, s))
line = pd.DataFrame(all_rows)
reg = line[line.exact].copy()
assert reg.groupby("side").size().nunique() == 1 and reg.groupby("point").size().eq(2).all()
univ = pd.DataFrame([lineup(p, s) for p in ot for s in (p["receiver"], p["puller"])])
review["matched_eligible_regulation_points"] = len(reg) // 2
review["matched_eligible_regulation_games"] = reg.game.nunique()
review["universe_points"] = len(ot)
print("Eligible", review, flush=True)
# Match the visible Minnesota slide exactly. Verify changes and the next point from the source sevens.
bydec = {d["point_id"]: d for d in decisions}
breaks = []
for d in decisions:
    if d["prior_breaks"] != "1.0" or not d["o_substitutions"]:
        continue
    p = byid[d["point_id"]]
    prev = byid[d["previous_point_id"]]
    s = p["receiver"]
    g = p["game"]
    t = p[s + "_team"]
    assert (
        prev["receiver"] == s
        and prev["break"] == 1
        and (prev["game"], prev["quarter"], prev["qgoals"] + 1) == (g, p["quarter"], p["qgoals"])
    )
    changes = len(set(p[s]["start_line"]) - set(prev[s]["end_line"]))
    assert changes == float(d["o_substitutions"]) and int(d["hold"]) == int(p["winner"] == s)
    sub = "0" if changes == 0 else ("1-3" if changes <= 3 else "4-6" if changes <= 6 else "7")
    clean = d["linked_no_timeout"] == "True"
    first = bydec[prev["point_id"]]
    before = byid.get(first["previous_point_id"])
    assert float(first["prior_breaks"]) == 0
    assert clean == (not any(r and (r["timeout"] or r["between_timeout"]) for r in (before, prev, p)))
    n, o, *_ = profile(g, t)

    def dl(z):
        return sum(role(o[a], n[a]) == "defense" for a in z)

    assert dl(p[s]["start_line"]) == float(d["d_leaning_players"])
    breaks.append(
        dict(
            game=g,
            team=t,
            point=d["point_id"],
            season=int(g[:4]),
            change_group=sub,
            changes=changes,
            hold=int(d["hold"]),
            clean=clean,
            starter_D=dl(p[s]["start_line"]),
            prior_D=dl(prev[s]["end_line"]),
            no_prior_timeout=d["history_no_timeout"] == "True",
            was_d7=d["previously_used_defensive_seven"] == "True",
        )
    )
br = pd.DataFrame(breaks)
full = br[br.clean & (br.season == 2026) & (br.changes == 7)]
assert len(full) == 266 and full.hold.sum() == 165
print(
    full.groupby("team")
    .agg(
        n=("game", "size"),
        holds=("hold", "sum"),
        earlier_D7=("was_d7", "sum"),
        mean_D=("starter_D", "mean"),
        previous_D=("prior_D", "mean"),
    )
    .round(2)
)


# Independent reproduction from raw point-start events, with the original cohort
# as the inclusion list. Compare event indices to the independent throws extract.
def verify_openings():
    starts = Counter()
    guys = Counter()
    history = defaultdict(Counter)
    for g, ps in gp.items():
        z = read(rawpaths[g])["data"]
        for p in ps:
            for s in SIDES:
                t = teamof(g, s)
                e = z[s + "Events"][p[s]["start_idx"]]
                if not p[s]["start_line"]:
                    continue
                for who in e["line"]:
                    history[g[:4], t, who][e["type"]] += 1
                    history[g, t, who][e["type"]] += 1
            if any(not p[s]["start_line"] for s in SIDES) or all(
                p[s]["first_action"] is None for s in SIDES
            ):
                continue
            a, b = [z[s + "Events"][p[s]["start_idx"]] for s in SIDES]
            if a["time"] != b["time"] or not (0 <= a["time"] < 720):
                continue
            clock = 720 - a["time"]
            k = (
                "1-10"
                if clock < 11
                else ("11-30" if clock < 31 else "31-60" if clock < 61 else "61+")
            )
            starts[k] += 1
            for s, e in zip(SIDES, (a, b)):
                if teamof(g, s) == "flyers" and e["type"] == 1:
                    guys[k, "Flyers pulls"] += 1
                    guys[k, "Fairfax"] += int("jfairfax" in e["line"])
    assert starts == Counter(reg[reg.side.eq("Pull")].band)
    for r in list(reg.itertuples()) + list(univ.itertuples()):
        p = byid.get(r.point) or next(x for x in ot if x["game"] == r.game)
        s = "home" if r.team == teamof(r.game, "home") else "away"
        roles = Counter()
        for who in p[s]["start_line"]:
            c = history[str(r.season), r.team, who] - history[r.game, r.team, who]
            total = c[1] + c[2]
            tag = (
                "unknown"
                if total < 20
                else ("O" if 10 * c[2] >= 7 * total else "D" if 10 * c[2] <= 3 * total else "mixed")
            )
            roles[tag] += 1
        assert [roles[l] for l in ROLE.values()] == [r.O, r.D, r.mixed, r.unknown]
    review["checked_lineup_role_counts"] = len(reg) + len(univ)
    return guys


def verify_deep():
    # All completed hucks at over 60 s, reclassified in the throws table by side
    # and local event index. Excel's game-quarter field is not used for matching.
    arr = throw_data
    h = arr[
        (arr.source_event_type.isin([18, 19]))
        & ((arr.ReceiverY - arr.ThrowerY) > 30)
        & (((arr.ReceiverX - arr.ThrowerX) ** 2 + (arr.ReceiverY - arr.ThrowerY) ** 2) > 1600)
        & (arr.ThrowerX.abs() <= 26.671)
        & (arr.ReceiverX.abs() <= 26.671)
        & arr.ReceiverY.between(0, 120)
        & arr.ThrowerY.between(0, 120)
        & arr.GameID.isin(gp)
    ]
    c = defaultdict(Counter)
    bounds = {}
    for p in points:
        if p["sec"] is not None and p["sec"] > 60:
            for s in SIDES:
                for i in range(p[s]["start_idx"] + 1, p[s]["end_idx"] + 1):
                    bounds[p["game"], s, i] = True
    for r in h.itertuples():
        if (r.GameID, r.source_side, r.source_side_idx) not in bounds:
            continue
        for k, a in [("catch", r.Receiver), ("throw", r.Thrower)]:
            if pd.isna(a) or a in ("unknown", "null", "none"):
                continue
            c[r.GameID, teamof(r.GameID, r.source_side), k][a] += 1
    mismatch = [k for k in c.keys() | usage.keys() if len(k[0]) > 4 and c[k] != usage[k]]
    review["independent_huck_count_mismatches"] = len(mismatch)
    if mismatch:
        print("Huck review", [(k, c[k] - usage[k], usage[k] - c[k]) for k in sorted(mismatch)[:8]])
    # Rebuild all possibly affected leader sets using the alternate data source.
    changed = Counter()
    for year, team, kind in sorted({(game[:4], t, key) for game, t, key in mismatch}):
        applicable = [
            g for g in gp if g[:4] == year and team in (teamof(g, "home"), teamof(g, "away"))
        ]
        for game in applicable:
            totals = sum((c[g, team, kind] for g in applicable if g != game), Counter())
            best = {a for a in totals if totals[a] == max(totals.values())}
            if best == profile(game, team)[6 if kind == "throw" else 7]:
                continue
            changed["different_leader_sets"] += 1
            for r in reg[(reg.game == game) & (reg.team == team)].itertuples():
                s = "home" if teamof(game, "home") == team else "away"
                alt = bool(set(byid[r.point][s]["start_line"]) & best)
                if alt != getattr(r, "top_" + ("catcher" if kind == "catch" else "thrower")):
                    changed["affected_" + kind + "_" + r.band + "_" + r.side] += 1
    assert {g for g, t, k in mismatch} == {"2025-05-09-SEA-OAK", "2025-05-30-OAK-COL"}
    assert not any("_1-10_" in k for k in changed)
    review["alternate_leader_sets_changed"] = changed["different_leader_sets"]
    review["alternate_lineup_leader_flags_changed"] = sum(
        x for k, x in changed.items() if k.startswith("affected")
    )
    print("Alternate leaders", changed)
    review["completed_hucks_with_known_thrower_in_leader_history"] = sum(
        sum(z.values()) for k, z in usage.items() if len(k[0]) == 4 and k[2] == "throw"
    )
    review["completed_hucks_with_known_catcher_in_leader_history"] = sum(
        sum(z.values()) for k, z in usage.items() if len(k[0]) == 4 and k[2] == "catch"
    )


guys = verify_openings()
verify_deep()
print("Independent cross-check", review)


def member_line(p, s):
    g = p["game"]
    t = p[s + "_team"]
    n, o, _, _, _, _, tt, tc = profile(g, t)
    return [
        (
            a,
            players.get((g[:4], t, a), a),
            ROLE[role(o[a], n[a])],
            o[a],
            n[a],
            int(a in tt),
            int(a in tc),
        )
        for a in p[s]["start_line"]
    ]


# Every universe point is traceable to the opening pull. Later replacements
# are counted relative to the immediately preceding seven and the original seven.
def describe_ot():
    lineups = []
    events = []
    observations = []
    for p in ot:
        g = p["game"]
        info = read(rawpaths[g])["data"]
        for s in [p["receiver"], p["puller"]]:
            side = "Receive" if s == p["receiver"] else "Pull"
            t = p[s + "_team"]
            x = p[s]
            start = x["start_line"]
            before = start
            members = member_line(p, s)
            ct = Counter(z[2] for z in members)
            first_gain = None
            own_timeouts = 0
            count_replaced = 0
            for j, e in enumerate(
                info[s + "Events"][x["start_idx"] : x["end_idx"] + 1], x["start_idx"]
            ):
                if e["type"] in (11, 12, 13, 14) and first_gain is None:
                    first_gain = j
                if e["type"] in (3, 5, 25):
                    new = seven(e.get("line"))
                    if e["type"] == 3:
                        own_timeouts += 1
                    delta = len(set(new) - set(before)) if new and before else None
                    if first_gain is not None and e["type"] == 3 and delta:
                        count_replaced += delta
                    events.append(
                        dict(
                            game=g,
                            team=t,
                            side=side,
                            source_index=j,
                            kind={
                                3: "own timeout",
                                5: "opponent timeout",
                                25: "injury or substitution",
                            }[e["type"]],
                            after_first_gain=first_gain is not None,
                            changes_from_prior=delta,
                            changes_from_opening=len(set(new) - set(start)) if new else None,
                            recorded_line=" ".join(new or []),
                        )
                    )
                    before = new
            one = dict(
                game=g,
                phase=games[g]["PlayoffRound"] or "regular",
                team=names[t],
                side=side,
                tied_at=p["pre_home"],
                **{k: ct[k] for k in ROLE.values()},
                crossovers=ct["D" if side == "Receive" else "O"],
                gained_disc=x["gains"] > 0,
                own_timeouts=own_timeouts,
                changes_at_own_timeout_after_first_gain=count_replaced,
                won=int(x["winner"] == s),
                post_timeout_conflict=int(bool(x["line_actor_conflicts"])),
            )
            for k in ROLE.values():
                one[k + "_players"] = " | ".join(z[1] for z in members if z[2] == k)
            lineups.append(one)
            for a, name, k, o, n, tt, tc in members:
                observations.append(
                    dict(
                        game=g,
                        team=names[t],
                        side=side,
                        player=a,
                        name=name,
                        role=k,
                        receiving_starts_elsewhere=o,
                        starts_elsewhere=n,
                        top_huck_thrower=tt,
                        top_huck_catcher=tc,
                    )
                )
    return pd.DataFrame(lineups), pd.DataFrame(events), pd.DataFrame(observations)


otlines, otevents, otmembers = describe_ot()
print(
    "Gained possession on D and changed at timeout",
    otlines[otlines.side == "Pull"]
    .groupby(["gained_disc", otlines.changes_at_own_timeout_after_first_gain.gt(0)])
    .won.agg(["size", "sum"]),
)
print("Missing names", otmembers[otmembers.player == otmembers.name].shape[0])

# Tables retain denominators and separate true zeroes from unavailable situations.
bands = ["61+", "31-60", "11-30", "1-10", "Universe"]
teams = sorted(set(reg.team) | set(univ.team), key=names.get)
roles = list(ROLE.values())


def metrics(z):
    n = len(z)
    out = {"lineups": n, "games": z.game.nunique()}
    if not n:
        return out
    for k in roles:
        out[k + "_per_seven"] = z[k].mean()
    for k, values in [
        ("any_crossover", z.crossover.gt(0)),
        ("huck_catch_leader", z.top_catcher),
        ("huck_throw_leader", z.top_thrower),
        ("multiple_top3_catchers", z.catchers.ge(2)),
        ("multiple_top3_throwers", z.throwers.ge(2)),
        ("distinct_top3_pair", z.pair),
    ]:
        out[k + "_rate"] = values.mean()
        out[k + "_lines"] = int(values.sum())
    for k in roles:
        out[k + "_slots"] = int(z[k].sum())
    hist = Counter(z.crossover)
    for k in range(8):
        out[f"crossovers_{k}"] = hist[k]
    if z.side.eq("Receive").all() and z.quarter.le(4).all():
        out.update(
            opening_possessions_with_huck=int(z.any_huck.sum()),
            opening_huck_rate=z.any_huck.mean(),
            huck_attempts=int(z.huck_count.sum()),
            huck_attempts_by_leader=int(z.leader_hucks.sum()),
            missing_throw_coordinates=int(z.missing_xy.sum()),
        )
    return out


def team_table():
    cols = [
        "season",
        "team",
        "game",
        "quarter",
        "side",
        "band",
        "crossover",
        "top_catcher",
        "top_thrower",
        "catchers",
        "throwers",
        "pair",
        "any_huck",
        "huck_count",
        "leader_hucks",
        "missing_xy",
        *roles,
    ]
    total = pd.concat([reg[cols], univ[cols]], ignore_index=True)
    results = []
    for scope, data in [("2021-26", total), ("2026", total[total.season.eq(2026)])]:
        for t in [None] + [i for i in teams if i in set(data.team)]:
            subset = data if t is None else data[data.team.eq(t)]
            for clock in bands:
                z = subset[subset.band == clock]
                for side in ["Receive", "Pull", "Both"]:
                    selected = z if side == "Both" else z[z.side.eq(side)]
                    results.append(
                        dict(
                            seasons=scope,
                            team=names[t] if t else "League",
                            clock=clock,
                            side=side,
                            **metrics(selected),
                        )
                    )
    r = pd.DataFrame(results)
    actual = r[r.lineups.gt(0)]
    assert (actual[[k + "_slots" for k in roles]].sum(axis=1) == 7 * actual.lineups).all()
    assert (actual[[f"crossovers_{i}" for i in range(8)]].sum(axis=1) == actual.lineups).all()
    assert (actual.crossovers_0 + actual.any_crossover_lines == actual.lineups).all()
    keys = ["seasons", "clock", "side"]
    for col in [
        "lineups",
        "O_slots",
        "D_slots",
        "mixed_slots",
        "unknown_slots",
        "any_crossover_lines",
        "huck_catch_leader_lines",
        "huck_throw_leader_lines",
    ]:
        assert (
            r[r.team.ne("League")].groupby(keys)[col].sum()
            == r[r.team.eq("League")].groupby(keys)[col].sum()
        ).all()
    return r


def break_table():
    out = []
    for year, z in [("2021-26", br), ("2026", br[br.season.eq(2026)])]:
        for label, d in [("Linked, no timeout", z[z.clean]), ("Timeouts included", z)]:
            for t in [None] + [i for i in teams if i in set(d.team)]:
                q = d if not t else d[d.team.eq(t)]
                for k in ["0", "1-3", "4-6", "7"]:
                    v = q[q.change_group == k]
                    out.append(
                        dict(
                            seasons=year,
                            filter=label,
                            team=names[t] if t else "League",
                            replacements=k,
                            opportunities=len(q),
                            starts=len(v),
                            fraction=len(v) / len(q),
                            games=v.game.nunique(),
                            holds=int(v.hold.sum()),
                            hold_rate=v.hold.mean(),
                            four_or_more_D=int(v.starter_D.ge(4).sum()),
                            D_per_seven=v.starter_D.mean(),
                        )
                    )
    a = pd.DataFrame(out)
    assert a.groupby(["seasons", "filter", "team"]).fraction.sum().sub(1).abs().max() < 1e-10
    return a


# Same team, same starting side and same game to limit bias from player availability.
def matched():
    key = ["team", "game", "side"]
    cols = ["top_catcher", "top_thrower", "no_crossover"]
    late = reg[reg.band.eq("1-10")][key + cols]
    base = reg[reg.band.eq("61+")].groupby(key)[cols].mean()
    joined = late.join(base, on=key, rsuffix="_early", how="left", validate="m:1")
    assert joined.notna().all().all()
    return joined.groupby("side")[cols + [k + "_early" for k in cols]].mean().to_dict("index")


def player_usage():
    # One opportunity per point and player. Compare to earlier starts only in
    # games with at least one observed start for the player on either side.
    counts = defaultdict(Counter)
    shown = Counter()
    for r in reg.itertuples():
        p = byid[r.point]
        s = p["receiver"] if r.side == "Receive" else p["puller"]
        for a, name, tag, _, _, _, _ in member_line(p, s):
            key = (r.team, a)
            shown[key] = name
            c = counts[key]
            c[r.side, r.band] += 1
            if r.band == "1-10":
                c[r.side, tag] += 1
                if r.side == "Receive":
                    c["hucks"] += p[s]["deep_attempts"].count(a)
                    c["clean_hucks"] += p[s]["deep_attempts"].count(a) * int(
                        not r.any_timeout and not p["injury"]
                    )
    eligible = defaultdict(Counter)
    for (g, t), group in reg.groupby(["game", "team"]):
        group_counts = Counter(zip(group.side, group.band))
        for a in rolehist[g, t, "start"]:
            eligible[t, a].update(group_counts)
    rows = []
    for (t, a), c in counts.items():
        if not c["Receive", "1-10"] and not c["Pull", "1-10"]:
            continue
        out = dict(team=names[t], name=shown[t, a], player=a)
        for s in ("Receive", "Pull"):
            for b in ("61+", "31-60", "11-30", "1-10"):
                key = s + "_" + b
                denom = eligible[t, a][s, b]
                assert c[s, b] <= denom
                out[key] = c[s, b]
                out[key + "_eligible"] = denom
            for k in roles:
                out[s + "_1-10_as_" + k] = c[s, k]
        out["hucks_1-10"] = c["hucks"]
        out["hucks_1-10_no_timeout_or_injury"] = c["clean_hucks"]
        rows.append(out)
    data = pd.DataFrame(rows)
    for s in ("Receive", "Pull"):
        assert int(data[s + "_1-10"].sum()) == 621 * 7
        assert (data[[s + "_1-10_as_" + k for k in roles]].sum(axis=1) == data[s + "_1-10"]).all()
    return data.sort_values(["team", "name", "player"])


def fairfax():
    name = "jfairfax"
    game = "2021-08-07-RAL-NY"
    assert players["2021", "flyers", name] == "Jacob Fairfax"
    info = read(rawpaths[game])["data"]
    a, h = info["awayEvents"], info["homeEvents"]
    assert a[210]["type"] == 1 and a[210]["time"] == 712 and name in a[210]["line"]
    assert a[212]["type"] == 11 and a[212]["defender"] == name and a[213]["type"] == 29
    assert (
        h[218]["thrower"] == "jwilliams" and h[218]["type"] == 22 and huck(h[218])[:2] == (True, True)
    )
    assert h[219]["type"] == 29
    assert any(
        r["GameID"] == game
        and r["source_side"] == "away"
        and r["source_side_idx"] == "212"
        and r["Defender"] == name
        and r["game_quarter"] == "2"
        for r in csvrows(SOURCE / "blocks.csv")
    )
    assert a[479]["type"] == 1 and name not in a[479]["line"] and name not in a[481]["line"]
    assert a[482]["type"] == 13 and a[484]["type"] == 3 and name in a[484]["line"]
    assert univ[univ.game.eq(game) & univ.team.eq("flyers")].D.item() == 7
    stats = []
    for r in reg[reg.team.eq("flyers")].itertuples():
        p = byid[r.point]
        s = "home" if p["home_team"] == "flyers" else "away"
        stats.append(
            dict(
                game=r.game,
                quarter=r.quarter,
                seconds=r.sec,
                side=r.side,
                clock=r.band,
                fairfax_started=int(name in p[s]["start_line"]),
            )
        )
    a = pd.DataFrame(stats)
    for k in bands[:-1]:
        z = a[(a.clock == k) & (a.side == "Pull")]
        assert guys[k, "Flyers pulls"] == len(z) and guys[k, "Fairfax"] == z.fairfax_started.sum()
    return a


assert review["first_throw_lineup_matches"] == 34 and len(otmembers) == 238
assert (
    otmembers.name.ne(otmembers.player).all()
    and otmembers.groupby(["game", "side"]).size().eq(7).all()
)
assert univ.groupby(["game", "side"]).size().eq(1).all()
assert univ[roles].to_numpy().tolist() == otlines[roles].to_numpy().tolist()
assert otlines[otlines.side.eq("Pull")].gained_disc.sum() == 11
assert otlines[otlines.side.eq("Pull")].changes_at_own_timeout_after_first_gain.gt(0).sum() == 7
team_results = team_table()
break_results = break_table()
fairfax_starts = fairfax()
player_results = player_usage()


def sensitivity(z):
    z = z[z.band.isin(["1-10", "61+"])]
    out = []
    for (band0, side), v in z.groupby(["band", "side"]):
        opposite = "D" if side == "Receive" else "O"
        out.append(
            dict(
                clock=band0,
                side=side,
                lineups=len(v),
                any_crossover=v.crossover.gt(0).mean(),
                role_from_early_points_only=v["early_" + opposite].gt(0).mean(),
                catch_leader=v.top_catcher.mean(),
                throw_leader=v.top_thrower.mean(),
            )
        )
    return out


audit = dict(
    checks=review,
    matched_same_game=matched(),
    exact_clocks=sensitivity(reg),
    same_band_clocks=sensitivity(line),
    close_fourth=sensitivity(reg[(reg.quarter == 4) & reg.margin.abs().le(1)]),
    first_three_quarters=sensitivity(reg[reg.quarter < 4]),
    no_timeouts=sensitivity(reg[~reg.any_timeout]),
    notes=[
        "Tied regulation and first-overtime points are excluded from sudden death. Two of the 17 double overtimes were playoff games.",
        "The throws export has one extra apparent Q6 in LA at Oakland on 2023-07-15. A repeated end-of-third-quarter marker accounts for it. Neither side started a point after OT1.",
        "One opening lineup had an actor conflict only after a later timeout. All 34 opening sevens agree with the first throw.",
        "Two Oakland games in May 2025 differ between the event logs and the throws export. The event logs determine huck leaders. Switching sources changes 44 presence flags across both metrics, none in the final 10 seconds.",
        "One early first-possession throw lacks valid field coordinates and contributes no detected huck.",
        "2026-07-18-PIT-CHI is a 0-0 schedule entry without throws or events. The throws export covers the 11 playoff games in 2026 without local event logs and none includes a sixth period.",
    ],
)
assert review["alternate_lineup_leader_flags_changed"] == 44
assert len(reg) == 51636 and reg.missing_xy.sum() == 1
assert reg.loc[reg.band.eq("1-10"), "game"].nunique() == 432
assert len(ot) == 17 and univ.playoff.sum() == 4
assert univ.team.nunique() == 16
sam = player_results[player_results.player.eq("svandusen")]
assert set(sam.team) == {"Pittsburgh Thunderbirds", "Colorado Apex"}
assert sam[
    [
        "Receive_61+",
        "Receive_61+_eligible",
        "Receive_1-10",
        "Receive_1-10_eligible",
        "Receive_1-10_as_D",
        "hucks_1-10_no_timeout_or_injury",
    ]
].sum().tolist() == [40, 401, 9, 12, 9, 5]
jacob = player_results[player_results.player.eq("jfairfax")]
assert jacob[
    ["Pull_61+", "Pull_61+_eligible", "Pull_1-10", "Pull_1-10_eligible", "Pull_1-10_as_O"]
].sum().tolist() == [10, 1124, 33, 35, 33]
otevents["team"] = otevents["team"].map(names)
for file, frame in [
    ("team_lineups", team_results),
    ("after_breaks", break_results),
    ("universe_points", otlines),
    ("universe_players", otmembers),
    ("universe_changes", otevents),
    ("fairfax_starts", fairfax_starts),
    ("player_usage", player_results),
]:
    dest = OUT / (file + ".csv")
    frame.to_csv(dest, index=False, float_format="%.9g")
    assert pd.read_csv(dest).shape == frame.shape
(OUT / "checks.json").write_text(json.dumps(audit, indent=2, allow_nan=False) + "\n")
print("Checked and wrote tables", len(team_results), len(break_results))

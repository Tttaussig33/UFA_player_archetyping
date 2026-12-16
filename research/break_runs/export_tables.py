"""Export the two study tables from saved aggregates, or check them without writes."""

import argparse
import csv
import io
import json
from math import isclose
from pathlib import Path

HERE = Path(__file__).resolve().parent
GUIDE = HERE.parents[1] / "Break_Runs"


def break_rates(results, coverage):
    records = results["year"]["by_year"]
    counts = {(r["year"], r["stage"]): r for r in records}
    seasons = {r["season"]: r for r in coverage}
    if len(counts) != len(records) or set(counts) != {(y, k) for y in seasons for k in (0, 1)}:
        raise ValueError("Expected one row per season and prior break count (0 or 1)")
    if sum(r["audited_games"] for r in coverage) != results["sources"]["games"]:
        raise ValueError("Game totals disagree with the cohort audit")
    yield ("season", "prior_breaks", "points", "points_with_turnover", "breaks",
           "turnover_pct", "conversion_pct", "break_pct")
    for (year, prior), row in sorted(counts.items()):
        n, t, b = row["points"], row["turnovers"], row["breaks"]
        if not 0 <= b <= t <= n or not t:
            raise ValueError(f"Invalid counts for {year}, {prior} prior breaks")
        if counts[year, 0]["points"] + counts[year, 1]["points"] > seasons[year]["linked_points"]:
            raise ValueError(f"Too many opportunities in {year}")
        yield year, prior, n, t, b, f"{100*t/n:.1f}", f"{100*b/t:.1f}", f"{100*b/n:.1f}"


def substitutions(results):
    model = results["exact"]["main"]
    for key in ("points", "games"):
        field = "n" if key == "points" else key
        if model[field] != results["sample"]["main"][key]:
            raise ValueError(f"Lineup model disagrees with the eligible sample for {key}")
    if sum(r["holds"] for r in model["rates"]) != sum(r["holds"] for r in results["policy"]["main"]["rates"].values()):
        raise ValueError("Exact and grouped counts must describe the same holds")
    rates = sorted(model["rates"], key=lambda r: int(r["changes"]))
    if [int(r["changes"]) for r in rates] != list(range(8)) or sum(r["n"] for r in rates) != model["n"]:
        raise ValueError("Substitution counts do not partition the one-break sample")
    pairs = {c["term"]: c for c in model["all_pairs"]}
    if len(pairs) != 28:
        raise ValueError("Expected 28 pairwise comparisons for the Holm correction")
    yield ("changes", "points", "holds", "observed_pct", "adjusted_pct", "vs_seven_pp",
           "ci95_low_pp", "ci95_high_pp", "holm_p")
    for record in rates:
        k = int(record["changes"])
        n, holds = record["n"], record["holds"]
        observed, adjusted = 100 * holds / n, record["standardized_pct"]
        if not isclose(observed, record["observed_pct"]):
            raise ValueError(f"Incorrect observed rate for {k} changes")
        row = (k, n, holds, f"{observed:.1f}", f"{adjusted:.1f}")
        if k == 7:
            yield row + ("", "", "", "")
            continue
        # The model stores seven minus k. Reverse the contrast and both limits.
        pair = pairs[f"7 vs {k}"]
        diff = -pair["estimate"]
        lower, upper = pair["ci95"]
        if not isclose(diff, adjusted - rates[7]["standardized_pct"], abs_tol=1e-7):
            raise ValueError(f"Inconsistent contrast for {k} changes")
        yield row + (f"{diff:.1f}", f"{-upper:.1f}", f"{-lower:.1f}", f"{pair['p_holm']:.3f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if a table is missing or differs")
    args = parser.parse_args()
    results = json.loads((HERE / "outcome_extensions.json").read_text(encoding="utf-8"))
    coverage = json.loads((HERE / "followup_audit.json").read_text(encoding="utf-8"))["coverage"]
    decisions = json.loads((HERE / "coaching_decisions.json").read_text(encoding="utf-8"))
    if results["sources"]["games"] != decisions["sources"]["games"]:
        raise ValueError("The season and lineup analyses use different game totals")
    tables = {"break_rates.csv": break_rates(results, coverage), "substitutions.csv": substitutions(decisions)}
    for name, rows in tables.items():
        target = GUIDE / name
        buf = io.StringIO()
        csv.writer(buf, lineterminator="\n").writerows(rows)
        if args.check:
            if not target.is_file() or target.read_text(encoding="utf-8") != buf.getvalue():
                raise SystemExit(f"Missing or out of date: {target}")
            print(f"Verified {name}")
        else:
            target.write_text(buf.getvalue(), encoding="utf-8")
            print(f"Wrote {name}")


if __name__ == "__main__":
    main()

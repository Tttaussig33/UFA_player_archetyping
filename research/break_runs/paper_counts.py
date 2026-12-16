"""Reproduce the point-level counts and paired game bootstrap for the break-run paper.

Run from the project root with .venv/bin/python research/break_runs/paper_counts.py.
Reads the preserved research data only. No files are changed.
"""
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
CSV = ROOT / 'artifacts/followup_decision_points.csv'
GAMES = ROOT / 'artifacts/followup_points.json'


def load_scored():
    audit = json.loads((ROOT / 'followup_audit.json').read_text())
    assert hashlib.sha256(CSV.read_bytes()).hexdigest() == audit['decision_rows_sha256']
    frame = pd.read_csv(CSV, low_memory=False)
    points = {p['point_id']: p for p in json.loads(GAMES.read_text()) if p['outcome'] == 'goal'}
    assert frame.point_id.is_unique and set(points) == set(frame.point_id)
    turnovers = {}
    for game, rows in frame.groupby('game'):
        folder = (ROOT.parent / 'dead_disc_study/raw_events' if game.startswith('2026')
                  else ROOT / 'artifacts/historical_raw')
        raw = json.loads((folder / (game + '.json')).read_text())['data']
        for pid in rows.point_id:
            point = points[pid]
            offense, defense = point['receiver'], point['puller']
            def events(side):
                span = point[side]
                return raw[side + 'Events'][span['start_idx']:span['end_idx'] + 1]
            lost = sum(e['type'] in {20, 21, 22, 23, 24} for e in events(offense))
            gained = sum(e['type'] in {11, 12, 13, 14} for e in events(defense))
            assert lost == gained == point[offense + '_losses'] == point[defense + '_possessions']
            turnovers[pid] = lost
    frame['offensive_losses'] = frame.point_id.map(turnovers)
    frame['opportunity'] = frame.offensive_losses.gt(0)
    frame['on_first_possession'] = frame.offensive_losses.eq(1) & frame['break'].eq(1)
    assert (frame['break'] <= frame.opportunity).all()
    return frame


def rates_by_game(z):
    # One row per game. The denominators for the conditional rates include
    # every point with an O-line turnover once, even if possession changed again.
    return z.groupby('game').agg(points=('game', 'size'), chances=('opportunity', 'sum'),
                                 breaks=('break', 'sum')).astype(int)


def rates(totals):
    points, chances, breaks = np.moveaxis(totals, -1, 0)
    return 100 * np.stack([chances / points, breaks / chances, breaks / points], axis=-1)


def stage_comparison(z, draws=10000, seed=20261207):
    games = sorted(z.game.unique())
    blocks = np.stack([rates_by_game(z[z.prior_breaks == k]).reindex(games, fill_value=0)
                       for k in (0, 1)], axis=1)
    print('First and second break: points, chances, breaks')
    print(blocks.sum(axis=0))
    print('Turnover percentage, conversion percentage, break percentage')
    obs = rates(blocks.sum(axis=0))
    print(obs.round(3))
    rng = np.random.default_rng(seed)
    gaps = []
    for i in range(0, draws, 100):
        sampled = rng.integers(0, len(games), (min(draws-i, 100), len(games)))
        estimates = rates(blocks[sampled].sum(axis=1))
        gaps.append(estimates[:, 1, :] - estimates[:, 0, :])
    print('Difference in percentage points with pointwise 95% intervals')
    print(np.vstack([obs[1] - obs[0], np.quantile(np.vstack(gaps), [.025, .975], axis=0)]).round(3))


def report():
    frame = load_scored()
    print('Scored points, known stages, linked points')
    print(len(frame), frame.prior_breaks.count(), frame.linked_no_timeout.sum())
    linked = frame[frame.linked_no_timeout]
    sample = linked[linked.season == 2026]
    first = sample[(sample.prior_breaks == 0) & (sample['break'] == 1)]
    next_points = frame[frame.previous_point_id.isin(first.point_id)]
    assert len(next_points) == next_points.previous_point_id.nunique()
    print('2026 first breaks, no linked successor, successor with timeout, available')
    print(len(first), len(first) - len(next_points), next_points.current_timeout.sum(),
          next_points.linked_no_timeout.sum())
    quarter = frame[(frame.game == '2026-05-02-CHI-MIN') & (frame.quarter == 1)]
    print(quarter[['point_id', 'pulling_team', 'break', 'offensive_losses',
                   'current_timeout', 'linked_no_timeout']].to_string(index=False))
    print('By season')
    print(linked[linked.prior_breaks <= 1].groupby(['season','prior_breaks'])['break'].agg(['sum','size','mean']))
    for label, z in [('2026', sample), ('All six seasons', linked)]:
        print(label)
        print(z.groupby('prior_breaks')['break'].agg(['sum', 'size', 'mean']))
        stage_comparison(z)
        nxt = z[z.prior_breaks == 1]
        print('Repeat breaks on the first D-line possession and on later possessions')
        first_pass = nxt.on_first_possession.sum()
        print(first_pass, nxt['break'].sum() - first_pass)
        print('Repeat breaks by season and whether the receiving team trailed')
        print(nxt.groupby(['season', nxt.score_margin_receiving.lt(0)])['break'].agg(['sum', 'size', 'mean']))
        assert nxt.prior_possessions.notna().all() and (nxt.prior_possessions % 2 == 0).all()
        for key in (nxt.score_margin_receiving.lt(0), nxt.prior_possessions.ge(4)):
            print(nxt.groupby(key)['break'].agg(['sum', 'size', 'mean']))
        known = nxt[nxt.o_substitutions.notna()]
        print('Minnesota lineup counts after one break')
        print(known.loc[known.receiving_team == 'windchill'].groupby('o_substitutions').hold.agg(['sum', 'size']))
        print(known.assign(full=known.o_substitutions.eq(7)).groupby('prior_point_seconds_band').full.agg(['sum','size','mean']))
        print(known[known.o_substitutions.eq(7)].groupby(known.receiving_team.eq('windchill')).hold.agg(['sum','size','mean']))


if __name__ == '__main__':
    report()

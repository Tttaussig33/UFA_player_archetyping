"""Cross-season checks in addition to the original modeling tests."""
from __future__ import annotations

import unittest

import numpy as np
import pandas as pd
from scipy.integrate import quad
from scipy.special import expit

from compare_history_windows import c1_window, history_windows
from modeling_data import build_history, eligible_throws
from modeling_models import log_odds, normal_quadrature, predict_c2_online
from test_modeling import history_rows


def multi_season_rows():
    current = history_rows()
    current['Year'] = '2026'
    current['cpoe'] = current.research_y - current.cp
    old = current.iloc[:2].copy()
    old['Year'] = '2025'
    old['research_date'] = '2025-05-01'
    old['research_split'] = 'history_only'
    old['GameID'] = 'old_game'
    old['throw_sig_id'] = ['old_a', 'old_b']
    return pd.concat([old, current], ignore_index=True)


class HistoryWindowTests(unittest.TestCase):
    def test_same_targets_and_only_all_seasons_has_prior_year_history(self):
        frames = history_windows(multi_season_rows())
        current = frames['2026_only'].set_index('throw_sig_id')
        all_years = frames['all_seasons'].set_index('throw_sig_id')
        self.assertEqual(current.loc['a', 'research_prior_n'], 0)
        self.assertEqual(all_years.loc['a', 'research_prior_n'], 2)
        self.assertEqual(all_years.loc['d', 'research_prior_n'], current.loc['d', 'research_prior_n'] + 2)
        self.assertAlmostEqual(all_years.loc['d', 'research_prior_residual_sum'] - current.loc['d', 'research_prior_residual_sum'], -.4)
        self.assertEqual(all_years.loc['a', 'research_latest_history_date'], '2025-05-01')
        for split in ['fit', 'validation']:
            self.assertEqual(int(frames['2026_only'].research_split.eq(split).sum()),
                             int(frames['all_seasons'].research_split.eq(split).sum()))
        self.assertEqual(int(frames['all_seasons'].research_split.eq('history_only').sum()), 2)

    def test_appending_or_changing_reserved_test_rows_cannot_change_development(self):
        rows = multi_season_rows()
        expected = history_windows(rows)
        future = rows.iloc[[-1]].copy()
        future['research_date'] = '2026-07-10'
        future['research_split'] = 'test'
        future['throw_sig_id'] = 'future'
        for y in [0, 1]:
            future['research_y'] = y
            actual = history_windows(pd.concat([rows, future], ignore_index=True))
            for window in expected:
                pd.testing.assert_frame_equal(expected[window], actual[window])

    def test_unknown_id_does_not_gain_older_unknown_player_history(self):
        rows = multi_season_rows()
        rows.loc[rows.research_split.eq('history_only'), 'research_player_id'] = ''
        frame = history_windows(rows)['all_seasons']
        unknown = frame.loc[frame.research_player_id.eq('')]
        self.assertTrue(unknown.research_prior_n.eq(0).all())

    def test_current_date_outcomes_cannot_change_either_window_history(self):
        rows = multi_season_rows()
        before = history_windows(rows)
        rows.loc[rows.research_date.eq('2026-05-02'), 'research_y'] = 1 - rows.loc[rows.research_date.eq('2026-05-02'), 'research_y']
        after = history_windows(rows)
        for window in before:
            a = before[window].set_index('throw_sig_id')
            b = after[window].set_index('throw_sig_id')
            self.assertEqual(a.loc['d', 'research_prior_residual_sum'], b.loc['d', 'research_prior_residual_sum'])

    def test_older_year_cannot_be_accidentally_used_as_c1_fitting_target(self):
        rows = multi_season_rows()
        rows.loc[rows.Year.eq('2025'), 'research_split'] = 'fit'
        frame = build_history(rows)
        with self.assertRaisesRegex(AssertionError, 'Older throws entered'):
            c1_window(frame, np.array([0, 1]), [100])

    def test_c2_all_seasons_posterior_matches_independent_integration(self):
        current = multi_season_rows().loc[lambda x: x.throw_sig_id.isin(['old_a', 'a', 'd'])].copy()
        windows = history_windows(current)
        results = {}
        for window, frame in windows.items():
            predictions = predict_c2_online(frame, [0, 1, .6], 81, np.full(len(frame), .75))
            results[window] = predictions[frame.research_split.eq('validation').to_numpy()][0]
        def expectation(power):
            return quad(lambda u: expit(log_odds([.8])[0] + u) ** power
                        * np.exp(-.5 * (u / .6) ** 2) / (.6 * np.sqrt(2 * np.pi)), -np.inf, np.inf)[0]
        self.assertAlmostEqual(results['2026_only'], expectation(2) / expectation(1), places=9)
        self.assertAlmostEqual(results['all_seasons'], expectation(3) / expectation(2), places=9)
        self.assertGreater(results['all_seasons'], results['2026_only'])

    def test_high_order_quadrature_handles_zero_tail_weights(self):
        with np.errstate(divide='raise', invalid='raise'):
            nodes, log_weights = normal_quadrature(481)
            frame = history_windows(multi_season_rows())['all_seasons']
            p = predict_c2_online(frame, [0, 1, .6], 481, np.full(len(frame), .75))
        self.assertEqual(len(nodes), 481)
        self.assertAlmostEqual(np.exp(log_weights).sum(), 1, places=12)
        self.assertTrue(np.isfinite(p[frame.research_split.eq('validation')]).all())


class OlderEligibilityTests(unittest.TestCase):
    def test_old_geometry_exclusions_and_schedule_dates(self):
        rows = []
        for i, (event, flags, x, distance) in enumerate([
            (18, (0, 0, 0), 0, 10),
            (20, (1, 1, 0), 0, 10),
            (22, (1, 0, 0), np.nan, 10),
            (24, (1, 0, 1), 0, 10),
            (18, (0, 0, 0), 0, 1)
        ]):
            rows.append({'GameID': '2025-02-01-team-team', 'throw_sig_id': str(i), 'Thrower': 'p',
                         'Receiver': '', 'source_event_type': event, 'turnover': flags[0], 'DroppedThrow': flags[1],
                         'stall': flags[2], 'cp': .8, 'cpoe': 1 if event == 20 else .2,
                         'ThrowerX': x, 'ThrowerY': 20, 'ReceiverX': 0, 'ReceiverY': 20 + distance,
                         'throw_distance': distance})
        games = pd.DataFrame([{'GameID': '2025-02-01-team-team', 'Year': '2025',
                               'StartTimestamp': '2025-06-01 15:00:00', 'PlayoffRound': ''}])
        eligible, _ = eligible_throws(pd.DataFrame(rows), games, seasons=[2025], strict_coordinates=False)
        self.assertEqual(len(eligible), 2)
        self.assertTrue(eligible.research_split.eq('history_only').all())
        self.assertTrue(eligible.research_date.eq('2025-06-01').all())
        self.assertTrue(eligible.research_y.eq(1).all())
        self.assertEqual(eligible.loc[eligible.source_event_type.eq(20), 'cpoe'].iloc[0], 1)


if __name__ == '__main__':
    unittest.main()

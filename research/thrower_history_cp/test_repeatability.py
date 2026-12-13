"""Focused checks for the frozen-history development diagnostic."""
from __future__ import annotations

import unittest

import numpy as np
import pandas as pd

from check_repeatability import HISTORY, freeze_history, group_contrast
from test_xgboost import example_throws
from xgboost_models import make_features


class RepeatabilityTests(unittest.TestCase):
    def test_history_and_group_are_fixed_across_all_assessment_games(self):
        raw = example_throws()
        fit = raw.loc[raw.research_split.eq('fit')]
        validation = raw.loc[raw.research_split.eq('validation')]
        frozen, players = freeze_history(fit, validation)
        for player, rows in frozen.groupby('research_player_id'):
            for col in HISTORY + ['research_early_group']:
                self.assertEqual(rows[col].nunique(), 1)
            prior = fit.loc[fit.research_player_id.eq(player)]
            expected_n = len(prior) if player else 0
            self.assertTrue(rows.research_prior_n.eq(expected_n).all())
            if player:
                expected_r = float((prior.research_y - prior.cp).sum())
                np.testing.assert_allclose(rows.research_prior_residual_sum, expected_r, atol=1e-12)
                self.assertTrue(rows.research_early_group.eq('above' if expected_r > 1e-12 else 'at_or_below').all())
        self.assertFalse(players.research_player_id.eq('').any())

    def test_changing_later_labels_cannot_change_groups_or_features(self):
        raw = example_throws()
        fit = raw.loc[raw.research_split.eq('fit')]
        validation = raw.loc[raw.research_split.eq('validation')].copy()
        before, p_before = freeze_history(fit, validation)
        validation['research_y'] = 1 - validation.research_y
        after, p_after = freeze_history(fit, validation)
        pd.testing.assert_frame_equal(p_before, p_after)
        pd.testing.assert_frame_equal(before[HISTORY + ['research_early_group']], after[HISTORY + ['research_early_group']])
        for model in ['X0', 'X1', 'X2']:
            pd.testing.assert_frame_equal(make_features(before, model, 800), make_features(after, model, 800))

    def test_test_period_and_late_history_are_rejected(self):
        raw = example_throws()
        fit = raw.loc[raw.research_split.eq('fit')]
        validation = raw.loc[raw.research_split.eq('validation')]
        with self.assertRaisesRegex(ValueError, 'declared validation'):
            freeze_history(fit, raw.loc[raw.research_split.ne('fit')])
        with self.assertRaisesRegex(ValueError, 'fitting-period'):
            freeze_history(pd.concat([fit, validation]), validation)

    def test_group_difference_uses_pooled_throw_denominators(self):
        frame = pd.DataFrame({'GameID': ['g1'] * 3 + ['g2'] * 3,
            'research_early_group': ['above', 'above', 'at_or_below', 'above', 'at_or_below', 'at_or_below'],
            'research_y': [1, 1, 1, 0, 0, 0]})
        p = np.array([.7, .7, .9, .5, .1, .1])
        result = group_contrast(frame, p, 'GameID', 1000, 11)
        self.assertAlmostEqual(result['difference_percentage_points'], 100 / 15)
        np.testing.assert_allclose(result['interval_95_percentage_points'], [-40, 20])
        self.assertEqual(result['valid_replicates'], 1000)


if __name__ == '__main__':
    unittest.main()

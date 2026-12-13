"""Check chronology, outcome exclusion, offsets and XGBoost fallbacks."""
from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

from modeling_data import HERE
from xgboost_models import (apply_fallback, chronological_folds, development_history,
                            fit_booster, make_features, matrix, tune_variant)


def example_throws():
    dates = ['2026-04-24', '2026-05-01', '2026-05-08', '2026-05-15', '2026-05-23',
             '2026-05-30', '2026-06-05', '2026-06-12', '2026-06-18', '2026-06-25', '2026-07-10']
    rng, rows = np.random.default_rng(710), []
    for day in dates:
        for j in range(40):
            p = .25 + .7 * (j % 20) / 19
            y = int(rng.random() < p)
            rows.append({'GameID': f'{day}_game{j % 2}', 'throw_sig_id': f'{day}_{j}',
                         'Year': '2026', 'research_date': day,
                         'research_split': 'fit' if day <= '2026-06-14' else
                                           ('validation' if day <= '2026-07-05' else 'test'),
                         'research_player_id': f'p{j % 5}' if j % 11 else '',
                         'research_y': y, 'cp': p, 'cpoe': y - p})
    return pd.DataFrame(rows)


class XGBoostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protocol = json.loads((HERE / 'xgboost_protocol.json').read_text())

    def test_reserved_outcomes_never_enter_development(self):
        raw = example_throws()
        expected = development_history(raw)
        raw.loc[raw.research_split.eq('test'), ['research_y', 'cp']] = [0, .999]
        actual = development_history(raw)
        pd.testing.assert_frame_equal(expected, actual)
        self.assertFalse(actual.research_split.eq('test').any())

    def test_current_and_future_outcomes_cannot_change_current_features(self):
        raw = example_throws()
        before = development_history(raw)
        affected = raw.research_date.ge('2026-06-18')
        raw.loc[affected, 'research_y'] = 1 - raw.loc[affected, 'research_y']
        after = development_history(raw)
        for variant in ['X0', 'X1', 'X2']:
            a = make_features(before.loc[before.research_date.le('2026-06-18')], variant, 800)
            b = make_features(after.loc[after.research_date.le('2026-06-18')], variant, 800)
            np.testing.assert_allclose(a, b, rtol=0, atol=1e-12)
        # Both games on the same date see identical player history.
        known = before.loc[before.research_player_id.ne('')]
        self.assertTrue(known.groupby(['research_player_id', 'research_date']).research_prior_n.nunique().eq(1).all())

    def test_features_require_no_current_outcome_or_identifier(self):
        frame = development_history(example_throws())
        expected = make_features(frame, 'X2', 800)
        reduced = frame[['cp', 'research_prior_n', 'research_prior_games', 'research_prior_residual_sum']]
        pd.testing.assert_frame_equal(expected, make_features(reduced, 'X2', 800))
        self.assertEqual(list(make_features(frame[['cp']], 'X0', 800)), ['research_logit_xcp'])
        d = matrix(frame, 'X2', 800)
        self.assertEqual(len(d.get_label()), 0)

    def test_zero_trees_recover_original_xcp_and_saved_offset(self):
        frame = development_history(example_throws()).iloc[:40]
        settings = {**self.protocol['search']['first_trial'], 'num_boost_round': 0}
        booster = fit_booster(matrix(frame, 'X0', 800, True), settings,
                              self.protocol['fixed_xgboost_parameters'])
        np.testing.assert_allclose(booster.predict(matrix(frame, 'X0', 800)), frame.cp, atol=1e-7, rtol=0)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'model.ubj'
            booster.save_model(path)
            restored = xgb.Booster(model_file=path)
            np.testing.assert_allclose(restored.predict(matrix(frame, 'X0', 800)), frame.cp, atol=1e-7, rtol=0)

    def test_no_history_and_unknown_throwers_use_exact_fallback(self):
        frame = pd.DataFrame({'research_prior_n': [0, 9, 9], 'research_player_id': ['a', '', 'a']})
        p = apply_fallback([.61, .62, .63], frame, [.91, .92, .93])
        np.testing.assert_array_equal(p, [.91, .92, .63])
        with self.assertRaisesRegex(ValueError, 'aligned'):
            apply_fallback([.6], frame, [.9])

    def test_tuning_folds_are_chronological_and_exclude_outer_validation(self):
        frame = development_history(example_throws())
        with self.assertRaisesRegex(ValueError, 'Only fitting'):
            chronological_folds(frame, self.protocol['inner_folds'])
        fit = frame.loc[frame.research_split.eq('fit')]
        folds = chronological_folds(fit, self.protocol['inner_folds'])
        assessed = set()
        for train, assess in folds:
            self.assertLess(train.research_date.max(), assess.research_date.min())
            self.assertTrue(train.research_split.eq('fit').all())
            self.assertTrue(assess.research_split.eq('fit').all())
            self.assertFalse(set(assess.throw_sig_id) & assessed)
            assessed.update(assess.throw_sig_id)
        repeated = [self.protocol['inner_folds'][0]] * 2
        with self.assertRaisesRegex(ValueError, 'overlap'):
            chronological_folds(fit, repeated)

    def test_changed_outer_labels_leave_tuning_results_identical(self):
        protocol = copy.deepcopy(self.protocol)
        protocol['search']['trials_per_variant'] = 2
        raw = example_throws()
        results = []
        for flip in [False, True]:
            rows = raw.copy()
            if flip:
                mask = rows.research_split.ne('fit')
                rows.loc[mask, 'research_y'] = 1 - rows.loc[mask, 'research_y']
            development = development_history(rows)
            folds = chronological_folds(development.loc[development.research_split.eq('fit')],
                                        protocol['inner_folds'])
            details, predictions, _ = tune_variant('X0', folds, protocol)
            results.append((details, predictions))
        self.assertEqual(results[0][0], results[1][0])
        for a, b in zip(results[0][1], results[1][1]):
            np.testing.assert_array_equal(a, b)


if __name__ == '__main__':
    unittest.main()

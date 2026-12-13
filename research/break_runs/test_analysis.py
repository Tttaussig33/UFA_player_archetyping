"""Checks for consequential sequence reconstruction and finite-streak logic."""
import itertools
import unittest

import numpy as np

from analyze import parse_stream, home_end, break_sequence, seven, build_pairs


LINE = [f"p{i}" for i in range(7)]


class SequenceChecks(unittest.TestCase):
    def test_hold_break_callahan_and_period_censoring(self):
        events = [
            {"type": 2, "line": LINE, "time": 0},
            {"type": 19, "thrower": "p0", "receiver": "p1"},
            {"type": 1, "line": LINE, "time": 40},
            {"type": 12, "defender": "p2"},
            {"type": 1, "line": LINE, "time": 100},
            {"type": 15}, {"type": 2, "line": LINE, "time": 700},
            {"type": 28},
            {"type": 1, "line": LINE, "time": 0}, {"type": 15},
        ]
        points, score, audit = parse_stream(events, "home")
        self.assertEqual(score, [2, 2])
        self.assertEqual([x["outcome"] for x in points], ["goal", "goal", "goal", "period_end", "goal"])
        self.assertEqual(points[1]["gains"], 1)
        self.assertEqual(points[3]["winner"], None)
        self.assertEqual((points[4]["quarter"], points[4]["qgoals"]), (2, 0))
        self.assertEqual(audit, {})

    def test_timeout_changes_closing_seven_and_retains_timing(self):
        changed = ["new"] + LINE[1:]
        events = [{"type": 2, "line": LINE, "time": 0},
                  {"type": 18, "thrower": "p0", "receiver": "p1"},
                  {"type": 3, "line": changed, "time": 20},
                  {"type": 19, "thrower": "new", "receiver": "p1"},
                  {"type": 5, "line": changed, "time": 30},
                  {"type": 1, "line": LINE, "time": 30}, {"type": 15}]
        points, _, _ = parse_stream(events, "home")
        self.assertEqual(points[0]["start_line"], sorted(LINE))
        self.assertEqual(points[0]["end_line"], sorted(changed))
        self.assertEqual(len(points[0]["timeouts"]), 1)
        self.assertEqual(len(points[0]["pre_action_timeouts"]), 0)
        self.assertEqual(len(points[1]["between_timeouts"]), 1)

    def test_unrecorded_actor_marks_lineup_uncertain(self):
        points, _, _ = parse_stream([{"type": 2, "line": LINE, "time": 0},
                                    {"type": 19, "thrower": "unlisted", "receiver": "p1"}], "home")
        self.assertEqual(points[0]["line_actor_conflicts"], [{"idx": 1, "actor": "unlisted"}])
        self.assertIsNone(seven(LINE[:6]))
        self.assertIsNone(seven(LINE[:6] + [LINE[0]]))

    def test_direction_resets_to_original_coin_toss_schedule(self):
        self.assertEqual([home_end(1, k) for k in range(4)], [0, 1, 0, 1])
        self.assertEqual([home_end(q, 0) for q in range(1, 5)], [0, 1, 0, 1])
        # Scorer identity does not change the end-flip rule after a goal.
        for q in range(1, 5):
            self.assertNotEqual(home_end(q, 4), home_end(q, 5))

    def test_break_indicator_reconstruction_exhaustive(self):
        for initial_receiver in [0, 1]:
            for scorers in itertools.product([0, 1], repeat=5):
                receiver = initial_receiver
                expected = []
                for scorer in scorers:
                    expected.append(int(scorer != receiver))
                    receiver = 1-scorer
                np.testing.assert_array_equal(break_sequence(np.array(scorers), initial_receiver), expected)

    def test_finite_streak_bias_small_exact_example(self):
        rates = []
        for seq in itertools.product([0, 1], repeat=3):
            following = [seq[i] for i in range(1, 3) if seq[i-1] == 1]
            if following:
                rates.append(sum(following)/len(following))
        self.assertAlmostEqual(sum(rates)/len(rates), 5/12)


if __name__ == "__main__":
    unittest.main()

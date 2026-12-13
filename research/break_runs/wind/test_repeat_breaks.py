import unittest

import pandas as pd

from repeat_breaks import LABELS, OUTDOOR, classify, load_data, summarize_teams


class WindConditionTest(unittest.TestCase):
    def test_boundaries_crosswind_indoor_and_missing(self):
        rows = [('outdoor_matched', 4.9, 4.9), ('outdoor_matched', 5, 5),
                ('outdoor_matched', 12, 0), ('outdoor_matched', 12, 9.9),
                ('outdoor_matched', 10, 10), ('indoor', 0, 0), ('roof_pending', 0, 0)]
        games = pd.DataFrame(rows, columns=['weather_status', 'model_wind_mph', 'along_field_mph'])
        self.assertEqual(classify(games).tolist(), ['calm', 'other', 'other', 'other', 'strong', 'indoor', 'unknown'])


class TeamCountsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.games, pairs = load_data()
        cls.eligible = pairs[pairs.linked_no_timeout]
        cls.teams = summarize_teams(cls.games, cls.eligible)

    def test_both_clubs_receive_game_exposure_and_only_defense_gets_the_chance(self):
        for condition, label in LABELS.items():
            games = self.games[self.games.condition.eq(condition)]
            chances = self.eligible[self.eligible.condition.eq(condition)]
            self.assertEqual(self.teams[f'{label} games'].sum(), 2 * len(games))
            self.assertEqual(self.teams[f'{label} chances'].sum(), len(chances))
            self.assertEqual(self.teams[f'{label} second breaks'].sum(), chances['break'].sum())

    def test_home_weather_uses_the_actual_venue(self):
        indy = self.teams[self.teams.Team.eq('Indianapolis AlleyCats')].iloc[0]
        home = self.games[self.games.HomeTeamID.eq('alleycats') & self.games.condition.isin(OUTDOOR)]
        self.assertEqual(indy['Outdoor home games with wind'], len(home))
        self.assertEqual(indy['Median home wind along field (mph)'], round(home.along_field_mph.median(), 2))
        self.assertGreater(indy['Indoor games'], 0)

    def test_zero_chances_has_no_rate(self):
        for label in LABELS.values():
            self.assertTrue(self.teams[f'{label} chances'].eq(0).equals(self.teams[f'{label} repeat rate (%)'].isna()))
        self.assertTrue(self.teams['Strong lengthwise chances'].eq(0).any())
        self.assertTrue(self.teams['Strong lengthwise repeat rate (%)'].eq(0).any())


if __name__ == '__main__':
    unittest.main()

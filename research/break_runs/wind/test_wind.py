import csv
import unittest
from collections import Counter
from datetime import datetime, timezone

from build import HERE, SOURCE, game_wind


class WindProjectionTest(unittest.TestCase):
    def setUp(self):
        self.site = {'site_key': 'field', 'axis_true_deg': '0'}
        self.start = datetime(2026, 5, 9, 22, tzinfo=timezone.utc)

    def weather(self, angle, hour=22):
        return {('field', f'2026-05-09T{hour:02}:00Z'):
                {'speed_mph': 10, 'wind_from_deg': angle}}

    def test_wind_from_south_helps_north_attacking_team(self):
        value = game_wind(self.start, self.site, self.weather(180))
        self.assertEqual(value['tailwind_toward_axis_mph'], 10)
        self.assertEqual(value['across_field_mph'], 0)

    def test_wind_from_north_hurts_north_attacking_team(self):
        value = game_wind(self.start, self.site, self.weather(0))
        self.assertEqual(value['tailwind_toward_axis_mph'], -10)
        self.assertEqual(value['along_field_mph'], 10)

    def test_crosswind(self):
        value = game_wind(self.start, self.site, self.weather(270))
        self.assertEqual(value['along_field_mph'], 0)
        self.assertEqual(value['across_field_mph'], 10)

    def test_half_hour_across_compass_zero(self):
        weather = {**self.weather(355), **self.weather(5, hour=23)}
        value = game_wind(self.start.replace(minute=30), self.site, weather)
        self.assertEqual(value['model_from_deg'], 0)
        self.assertEqual(value['tailwind_toward_axis_mph'], -10)
        self.assertEqual(value['across_field_mph'], 0)

    def test_missing_bracketing_hour(self):
        value = game_wind(self.start.replace(minute=30), self.site, self.weather(180))
        self.assertEqual(value, {})

    def test_no_axis_keeps_ambient_weather(self):
        self.site['axis_true_deg'] = ''
        value = game_wind(self.start, self.site, self.weather(270))
        self.assertEqual(value, {'model_wind_mph': 10, 'model_from_deg': 270})


class ReviewedGamesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (HERE / 'game_wind.csv').open(newline='') as handle:
            cls.games = {r['game_id']: r for r in csv.DictReader(handle)}

    def test_roofs_do_not_follow_the_team(self):
        home = [r for k, r in self.games.items() if k.endswith('-IND')]
        self.assertEqual(Counter(r['roof'] for r in home), {'indoor': 20, 'outdoor': 15})
        road = self.games['2026-07-18-IND-TOR']
        self.assertEqual(road['roof'], 'outdoor')
        for r in home:
            if r['roof'] == 'indoor':
                self.assertEqual(float(r['along_field_mph']), 0)
                self.assertEqual(r['model_from_deg'], '')
        self.assertEqual(self.games['2022-04-30-MTL-TOR']['weather_status'], 'roof_pending')

    def test_missing_and_indoor_are_distinct(self):
        for r in self.games.values():
            if r['weather_status'] in ('roof_pending', 'venue_unreviewed', 'outdoor_axis_pending'):
                self.assertEqual(r['along_field_mph'], '')
                self.assertEqual(r['across_field_mph'], '')

    def test_kuntz_source_checks(self):
        with (SOURCE / 'kuntz_station_check.csv').open(newline='') as handle:
            station = {r['game_id']: r for r in csv.DictReader(handle)}
        for game, along, across, observed in (
                ('2026-05-09-MAD-IND', 2.6, 10.6, 270),
                ('2026-05-15-MIN-IND', 8.0, 3.1, 160)):
            row = self.games[game]
            self.assertEqual((float(row['along_field_mph']), float(row['across_field_mph'])),
                             (along, across))
            self.assertEqual(int(station[game]['wind_from_deg']), observed)
        self.assertEqual(station['2026-07-11-PIT-IND']['wind_from_deg'], '')
        self.assertEqual(float(station['2026-07-11-PIT-IND']['speed_mph']), 0)


if __name__ == '__main__':
    unittest.main()

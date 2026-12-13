"""Join the audited games to independent venue and weather records."""
import csv
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / 'sources'
DB = HERE.parents[2] / 'data/database-exports/2026-10-12/games.csv'
POINTS = HERE.parent / 'artifacts/followup_decision_points.csv'
OFFSETS = {'EDT': -4, 'CDT': -5, 'MDT': -6, 'PDT': -7}
FIELDS = ['game_id', 'venue', 'scheduled_local', 'scheduled_utc', 'roof',
          'weather_status', 'site_key', 'latitude', 'longitude', 'axis_true_deg',
          'model_wind_mph', 'model_from_deg', 'along_field_mph', 'across_field_mph',
          'tailwind_toward_axis_mph']


def read(path):
    with path.open(newline='', encoding='utf-8-sig') as handle:
        return list(csv.DictReader(handle))


def index(rows, key):
    keyed = {key(row): row for row in rows}
    if len(keyed) != len(rows):
        raise ValueError('Duplicate source key')
    return keyed


def utc_label(dt):
    return dt.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')


def wind_vector(row):
    speed = float(row['speed_mph'])
    bearing = float(row['wind_from_deg'])
    if not (math.isfinite(speed) and speed >= 0 and 0 <= bearing <= 360):
        raise ValueError(f'Invalid wind {row}')
    angle = math.radians(bearing)
    return -speed * math.sin(angle), -speed * math.cos(angle)


def game_roof(site, start):
    if site['outdoor_months']:
        first, last = map(int, site['outdoor_months'].split('-'))
        if not first <= start.month <= last:
            return 'unconfirmed'
    return site['roof']


def game_wind(start, site, weather):
    hour = start.replace(minute=0, second=0, microsecond=0)
    elapsed = (start - hour).total_seconds() / 3600
    lo = weather.get((site['site_key'], utc_label(hour)))
    hi = weather.get((site['site_key'], utc_label(hour + timedelta(hours=1))))
    if lo is None or (elapsed and hi is None):
        return {}
    east, north = wind_vector(lo)
    if elapsed:
        east_hi, north_hi = wind_vector(hi)
        east += elapsed * (east_hi - east)
        north += elapsed * (north_hi - north)
    speed = math.hypot(east, north)
    bearing = math.degrees(math.atan2(-east, -north)) % 360
    out = {'model_wind_mph': round(speed, 1),
           'model_from_deg': round(bearing) % 360 if speed > 0.05 else ''}
    if site['axis_true_deg']:
        axis = math.radians(float(site['axis_true_deg']))
        tail = east * math.sin(axis) + north * math.cos(axis)
        cross = east * math.cos(axis) - north * math.sin(axis)
        out.update(along_field_mph=round(abs(tail), 1),
                   across_field_mph=round(abs(cross), 1),
                   tailwind_toward_axis_mph=round(tail, 1) or 0.0)
    return out


def main():
    rows = read(SOURCE / 'league_game_locations.csv')
    league = index(rows, lambda r: r['game_id'])
    audited = {r['game'] for r in read(POINTS)}
    if set(league) != audited:
        raise ValueError('League game IDs differ from the audited points cohort')
    schedule = index([r for r in read(DB) if r['GameID'] in audited], lambda r: r['GameID'])
    sites = index(read(SOURCE / 'venues.csv'), lambda r: (r['home_code'], r['league_venue']))
    weather = index(read(SOURCE / 'hourly_wind.csv'), lambda r: (r['site_key'], r['utc_hour']))
    output = []
    for game_id, game in sorted(league.items()):
        raw = schedule[game_id]
        tz = timezone(timedelta(hours=OFFSETS[raw['StartTimezone']]))
        start = datetime.fromisoformat(raw['StartTimestamp']).replace(tzinfo=tz)
        league_start = datetime.fromisoformat(game['start_offset'])
        if (start != league_start or start.utcoffset() != league_start.utcoffset()
                or raw['StartTimezone'] != game['zone'] or not game['venue']):
            raise ValueError(f'Venue or schedule disagreement for {game_id}')
        result = dict(game_id=game_id, venue=game['venue'], scheduled_local=start.isoformat(),
                      scheduled_utc=utc_label(start), roof='unreviewed', weather_status='venue_unreviewed')
        home = game_id.rsplit('-', 1)[1]
        site = sites.get((home, game['venue']))
        if site:
            result.update({k: site[k] for k in ['site_key', 'latitude', 'longitude', 'axis_true_deg']})
            result['roof'] = game_roof(site, start)
            if result['roof'] == 'indoor':
                result.update(weather_status='indoor', along_field_mph=0.0, across_field_mph=0.0)
            elif result['roof'] == 'unconfirmed':
                result['weather_status'] = 'roof_pending'
            elif result['roof'] == 'outdoor':
                matched = game_wind(start, site, weather)
                result.update(matched)
                if 'along_field_mph' in matched:
                    result['weather_status'] = 'outdoor_matched'
                elif matched:
                    result['weather_status'] = 'outdoor_axis_pending'
                else:
                    result['weather_status'] = 'outdoor_weather_pending'
            else:
                raise ValueError(f'Invalid roof classification {site}')
        output.append(result)
    with (HERE / 'game_wind.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)


if __name__ == '__main__':
    main()

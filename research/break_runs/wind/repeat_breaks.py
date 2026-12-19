"""Compare second-break chances by wind, counting each opportunity once."""
import json
import sys

import numpy as np
import pandas as pd
from scipy.linalg import qr

from build import DB, HERE, POINTS

sys.path.insert(0, str(HERE.parent))
from followup_stats import cluster_rates, coefficient, fit_cluster_ols, rate_contrast


OUTDOOR = ('calm', 'other', 'strong')
GROUPS = (*OUTDOOR, 'indoor', 'unknown')
LABELS = {'calm': 'Calm', 'other': 'Other outdoor', 'strong': 'Strong lengthwise', 'indoor': 'Indoor'}


def classify(games):
    group = pd.Series('unknown', index=games.index)
    outdoor = games.weather_status.eq('outdoor_matched')
    if games.loc[outdoor, ['model_wind_mph', 'along_field_mph']].isna().any().any():
        raise ValueError('Matched games must have wind estimates')
    group[outdoor] = 'other'
    group[outdoor & games.model_wind_mph.lt(5)] = 'calm'
    group[outdoor & games.along_field_mph.ge(10)] = 'strong'
    group[games.weather_status.eq('indoor')] = 'indoor'
    return group


def load_data():
    wind = pd.read_csv(HERE / 'game_wind.csv').rename(columns={'game_id': 'game'})
    wind['condition'] = classify(wind)
    fixtures = pd.read_csv(DB, usecols=['GameID', 'Year', 'HomeTeamID', 'AwayTeamID']).rename(columns={'GameID': 'game'})
    games = wind.merge(fixtures, on='game', validate='one_to_one')
    points = pd.read_csv(POINTS)
    if set(points.game) != set(games.game) or len(games) != len(wind) or not points.point_id.is_unique:
        raise ValueError('Game or point identities do not match')
    pairs = points.loc[points.prior_breaks.eq(1)].copy()
    previous = points.set_index('point_id').loc[pairs.previous_point_id].set_axis(pairs.index)
    if not (previous['break'].eq(1) & previous.prior_breaks.eq(0) & previous.game.eq(pairs.game)
            & previous.quarter.eq(pairs.quarter) & previous.pulling_team.eq(pairs.pulling_team)).all():
        raise ValueError('A second-break opportunity does not follow the same team’s first break')
    pairs = pairs.merge(games[['game', 'site_key', 'condition', 'HomeTeamID', 'AwayTeamID']], on='game', validate='many_to_one')
    pairs['home_pulling'] = pairs.pulling_team.eq(pairs.HomeTeamID)
    if not ((pairs.home_pulling & pairs.receiving_team.eq(pairs.AwayTeamID)) |
            (pairs.pulling_team.eq(pairs.AwayTeamID) & pairs.receiving_team.eq(pairs.HomeTeamID))).all():
        raise ValueError('Point teams disagree with game participants')
    return games, pairs


def rates(games, pairs):
    result = {}
    for condition in GROUPS:
        group = pairs[pairs.condition.eq(condition)]
        result[condition] = {'games': int(games.condition.eq(condition).sum()),
                             'games_with_chances': group.game.nunique(), 'chances': len(group),
                             'second_breaks': int(group['break'].sum()),
                             'rate': float(group['break'].mean()) if len(group) else None}
    return result


def adjusted_contrast(pairs):
    # Use all matched outdoor opportunities. The reference group is calm outdoors.
    cols = ['season', 'quarter', 'pulling_team', 'receiving_team', 'site_key']
    group = pairs[pairs.condition.isin(OUTDOOR)].dropna(subset=[*cols, 'score_margin_receiving', 'elapsed']).copy()
    base = pd.DataFrame({'intercept': 1., 'home_pulling': group.home_pulling.astype(float),
                         'score_margin': group.score_margin_receiving, 'elapsed_minutes': group.elapsed / 60,
                         'other_outdoor': group.condition.eq('other').astype(float)}, index=group.index)
    nuisance = pd.concat([base, pd.get_dummies(group[cols].astype(str), drop_first=True, dtype=float)], axis=1)
    # Some sites only host one club. Drop linearly redundant nuisance columns while
    # preserving the full adjustment space, then verify the wind contrast is identified.
    _, _, pivots = qr(nuisance.to_numpy(), mode='economic', pivoting=True)
    rank = np.linalg.matrix_rank(nuisance)
    X = nuisance.iloc[:, pivots[:rank]].copy()
    X['strong'] = group.condition.eq('strong').astype(float)
    b, cov, diagnostics = fit_cluster_ols(X, group['break'], group.game)
    if diagnostics['rank'] != X.shape[1]:
        raise ValueError('Strong wind and calm cannot be distinguished after adjustment')
    # Compare predictions over the same set of teams and outdoor game conditions.
    assert 'other_outdoor' in X
    weights = X.mean().copy()
    weights['other_outdoor'] = 0.
    standardized = {}
    for condition in OUTDOOR:
        weights['other_outdoor'] = float(condition == 'other')
        weights['strong'] = float(condition == 'strong')
        standardized[condition] = 100 * float(weights.to_numpy() @ b)
    return {**coefficient(b, cov, diagnostics, list(X.columns), 'strong'), 'diagnostics': diagnostics,
            'standardized_pct':standardized}


def summarize_teams(games, eligible):
    teams = pd.read_csv(DB.with_name('teams.csv'))
    home = games.rename(columns={'HomeTeamID': 'TeamID'}).assign(location='home')
    away = games.rename(columns={'AwayTeamID': 'TeamID'}).assign(location='away')
    appearances = pd.concat([home, away], ignore_index=True)
    seasons = appearances[['TeamID', 'Year']].drop_duplicates()
    names = seasons.merge(teams[['TeamID', 'Year', 'FullName']], on=['TeamID', 'Year'], validate='one_to_one')
    if len(names) != len(seasons):
        raise ValueError('Missing team name for an audited season')
    latest = names.sort_values('Year').drop_duplicates('TeamID', keep='last').set_index('TeamID').FullName
    records = []
    for team, games_played in appearances.groupby('TeamID'):
        chances = eligible[eligible.pulling_team.eq(team)]
        row = {'Team': latest[team]}
        for loc in ('home', 'away'):
            subset = games_played[games_played.location.eq(loc)]
            row[f'Audited {loc} games'] = len(subset)
            outdoor = subset[subset.condition.isin(OUTDOOR)]
            row[f'Outdoor {loc} games with wind'] = len(outdoor)
            row[f'Median {loc} wind along field (mph)'] = round(outdoor.along_field_mph.median(), 2) if len(outdoor) else None
            row[f'Strong lengthwise {loc} games'] = int(outdoor.condition.eq('strong').sum())
        row['Games with unresolved wind'] = int(games_played.condition.eq('unknown').sum())
        for condition, label in LABELS.items():
            attempts = chances[chances.condition.eq(condition)]
            row[f'{label} games'] = int(games_played.condition.eq(condition).sum())
            row[f'{label} second breaks'] = int(attempts['break'].sum())
            row[f'{label} chances'] = len(attempts)
            row[f'{label} repeat rate (%)'] = round(100 * attempts['break'].mean(), 1) if len(attempts) else None
        records.append(row)
    return pd.DataFrame(records).sort_values('Team').reset_index(drop=True)


def main():
    games, pairs = load_data()
    eligible = pairs[pairs.linked_no_timeout]
    by_team = summarize_teams(games, eligible)
    league = rates(games, eligible)
    for condition, label in LABELS.items():
        for column, key in [('second breaks', 'second_breaks'), ('chances', 'chances')]:
            if by_team[f'{label} {column}'].sum() != league[condition][key]:
                raise ValueError(f'Team and league totals disagree for {condition}')
    extremes = eligible[eligible.condition.isin(['strong', 'calm'])]
    sampled = cluster_rates(extremes, key='condition', levels=['strong', 'calm'])
    raw = rate_contrast(sampled, 'strong', 'calm')
    result = {'audited_games': len(games), 'franchises': len(by_team),
              'matched_outdoor': sum(league[c]['games'] for c in OUTDOOR),
              'reviewed_outdoor_fields': int(games.loc[games.condition.isin(OUTDOOR), 'site_key'].nunique()),
              'teams_with_outdoor_home': int(by_team['Outdoor home games with wind'].gt(0).sum()),
              'teams_with_outdoor_away': int(by_team['Outdoor away games with wind'].gt(0).sum()),
              'rates': league, 'raw_strong_minus_calm': raw,
              'adjusted_strong_minus_calm': adjusted_contrast(eligible),
              'including_timeouts': rates(games, pairs)}
    by_team.to_csv(HERE / 'team_wind_summary.csv', index=False)
    (HERE / 'repeat_break_results.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()

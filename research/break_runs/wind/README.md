# Wind at UFA games

The study covers all 27 franchises that played in the 821 audited regular-season games from 2021 through 2026. We matched wind to the scheduled start at 31 outdoor fields in 597 games. Each franchise has home and away games in this group. Twenty other games took place indoors, and 204 still have unresolved wind exposure. [Team-by-team breakdown](team_wind_summary.csv) · [Weather for each game](game_wind.csv)

## Did the same team break again?

After a team scored its first break, we checked whether it scored again on the next point of the same quarter. Each chance belongs to the team that just broke. A gap or a recorded timeout ends the eligible run under the same rule as the main report.

| Wind at scheduled start | Games | Second breaks / chances | Repeat rate |
|---|---:|---:|---:|
| Calm outdoors, total wind under 5 mph | 209 | 338 / 1,082 | 31.2% |
| Strong wind along the field, at least 10 mph | 36 | 65 / 167 | 38.9% |
| Other matched outdoor conditions | 352 | 517 / 1,677 | 30.8% |
| Indoors | 20 | 30 / 115 | 26.1% |

The strong-wind rate was 7.7 percentage points above the calm rate (95% interval −1.3 to +16.9, p = 0.096). After accounting for both teams, home advantage, venue, season, quarter, clock and score margin, the gap was +5.2 points (95% interval −4.1 to +14.4, p = 0.274). Both comparisons were statistically inconclusive. We used a linear probability model for the adjusted comparison and accounted for related points within each game. The unadjusted interval resamples whole games 10,000 times. Including runs with recorded timeouts gave 41.6% in strong wind and 34.5% in calm conditions. [League results](repeat_break_results.json) · [Analysis](repeat_breaks.py)

The team table shows the number of outdoor games matched at home and away, each club’s typical wind along the field, and its second breaks and chances in each condition. Teams use their most recent name in the audited seasons. Vegas had the highest median wind along the field at home (9.3 mph over 12 matched home games), followed by Oakland (8.3 mph over 27) and Toronto (6.4 mph over 29). Twenty-one teams had fewer than ten chances to break again in strong wind, including five with none. Each team’s game counts include its appearances on either side of the matchup. Each scoring chance is counted once across the league. [All 27 teams](team_wind_summary.csv)

The 5 and 10 mph cutoffs define this exploratory comparison. We use estimated wind speed at game start, including both possible directions along the field. Testing whether a first break into the wind leads to a second break with the wind still requires an independent record of which end the team attacked.

## What happened in Indianapolis

The AlleyCats played 20 of their 35 audited home games inside Grand Park Events Center, five per season from 2021 through 2024. They also played one home game outdoors in each of those four seasons, at Westfield High School, Carroll Stadium, Brebeuf or Beech Grove. Their 11 audited home games in 2025–26 took place outdoors at Kuntz Stadium. For Indianapolis road games, the host venue determines exposure. The league’s 2022 preview describes Grand Park games as indoor, and local coverage confirms the outdoor doubleheader at Carroll. [League preview](https://watchufa.com/league/news/2022-audl-week-12-preview-indianapolis-alleycats-madison-radicals-friday-feature) · [Carroll game report](https://readthereporter.com/DailyEdition/2022-07-24.pdf#page=10) · [Kuntz Stadium](https://parks.indy.gov/parks/kuntz-soccer-sports-complex/)

Kuntz runs roughly north–south. These are estimates at the scheduled start. The nearby Eagle Creek Airpark reading was taken seven minutes earlier in each example.

| 2026 opponent and date | Wind along the field | Wind across the field | Eagle Creek observation |
|---|---:|---:|---|
| Madison, May 9 | 2.6 mph toward the north | 10.6 mph | 15.0 mph from the west |
| Minnesota, May 15 | 8.0 mph toward the north | 3.1 mph | 9.2 mph from the south-southeast |
| Pittsburgh, July 11 | 1.4 mph toward the south | 2.7 mph | Calm |

Indianapolis recorded seven straight first-quarter breaks against Pittsburgh on July 11. The opening weather estimate and the station reading give little indication of a strong wind blowing down the field at the start of that run. A particular break can be labeled upwind or downwind once a video landmark or game record identifies which end the team attacked. [Validated break sequences](../review_examples.json) · [Game estimates](game_wind.csv) · [Station readings](sources/kuntz_station_check.csv)

## Wind at the start of three games with long runs

| First-quarter run | Wind along the field | Wind across the field |
|---|---:|---:|
| Minnesota broke Chicago 8 times, May 2, 2026 | 1.4 mph | 7.8 mph |
| Indianapolis broke Pittsburgh 7 times, July 11, 2026 | 1.4 mph | 2.7 mph |
| Austin broke Vegas 6 times, May 16, 2026 | 11.7 mph | 5.7 mph |

Of these three games selected for film review, Austin had the strongest estimated wind advantage for a team attacking the favorable end. The other two runs began in games with little estimated lengthwise wind. [Point sequences](../review_examples.json) · [Weather for each game](game_wind.csv)

## Coverage

| Game status | Games | Use in a break-run comparison |
|---|---:|---|
| Outdoor, wind and field direction available | 597 | Compare lengthwise wind, crosswind and outdoor calm |
| Indoor at Grand Park Events Center | 20 | Separate indoor group with zero exposure to outdoor wind |
| Outdoor, exact field pending | 1 | Westfield High School has two outdoor fields with different bearings. Weather is available. |
| Seasonal roof pending | 1 | Toronto on April 30, 2022. The stadium has a winter dome. |
| Venue named, field review pending | 202 | Start time and venue are available. Exposure is unknown. |
| **Total** | **821** | |

Missing exposure stays blank. Strong crosswinds remain outside the outdoor calm group. Toronto and St. Paul have winter domes. The registry treats May through September as their open-air season and flags dates outside that window for review. [Toronto facility](https://kpe.utoronto.ca/facility/varsity-centre-arena/varsity-dome) · [Concordia’s transition to outdoor play in April 2026](https://cspbears.com/news/2026/2/11/lacrosse-2026-golden-bear-lacrosse-season-preview.aspx)

## Data and reproduction

- **Schedule.** The UFA games feed supplies the venue recorded for each game. All 821 game IDs match the audited point cohort. The league’s start time and offset agree with the ShownSpace schedule in every case. These are scheduled starts. Delays and elapsed time between points can change the relevant weather hour. [League games feed](https://www.backend.ufastats.com/api/v1/games?date=2021-01-01:2026-12-31) · [Audited fixture list](sources/league_game_locations.csv)
- **Field direction.** The venue registry identifies the playing surface on north-up aerial imagery. Bearings are approximate, rounded to 5°, and measured clockwise from true north. The opposite end is 180° away. Each venue row links to its map and a venue source. Where a schedule uses a complex name, the registry records the stadium used or leaves the direction open. [Field registry](sources/venues.csv) · [Esri World Imagery](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer)
- **Weather.** Open-Meteo’s ERA5 archive estimates hourly 10-metre wind over a roughly 25-km grid. We retained the source hours spanning the scheduled start through three hours afterward, including both surrounding hours for a start between hours. The game table uses the starting time, interpolating the east and north components when necessary. The game table’s signed value is positive when the wind helps play toward the listed field bearing. The lengthwise and cross-field columns are magnitudes. [Saved hourly data](sources/hourly_wind.csv) · [ERA5 method](https://open-meteo.com/en/docs/historical-weather-api) · [Example archive query](https://archive-api.open-meteo.com/v1/archive?latitude=39.79&longitude=-86.189&start_date=2026-05-09&end_date=2026-05-15&hourly=wind_speed_10m,wind_direction_10m,wind_gusts_10m&wind_speed_unit=mph&timezone=GMT&models=era5)
- **Station check at Kuntz.** We matched the nearest valid routine Eagle Creek Airpark observation within 30 minutes of each scheduled start. Ten of 11 games had one. An airport reading of zero speed has no compass direction. The station comparison is separate from the common ERA5 estimate. [Observed readings](sources/kuntz_station_check.csv) · [Iowa Environmental Mesonet archive query](https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=EYE&data=drct&data=sknt&year1=2025&month1=5&day1=10&year2=2026&month2=7&day2=13&tz=Etc%2FUTC&format=onlycomma&latlon=no&elev=no&missing=M&trace=T&direct=no&report_type=3)
- **Point direction.** The point logs reconstruct switches between two ends within a quarter. A verified opening direction or another identifiable point in that quarter can attach compass labels to the sequence. Until then the weather identifies which physical end was downwind, while the upwind-break continuation question remains open. [Break-run methods](../README.md)

From the repository root, run the following using the preserved schedule and audited point export.

```sh
python3 research/break_runs/wind/build.py
.venv/bin/python research/break_runs/wind/repeat_breaks.py
.venv/bin/python -m unittest discover -s research/break_runs/wind -p 'test_*.py'
```

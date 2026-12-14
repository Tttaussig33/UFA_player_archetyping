# Who plays the last few seconds of a quarter?

**Research question**  
As time runs out, how does the composition of the starting seven change for the team receiving the pull and the team defending it? How often do those sevens include players who usually throw or catch deep?

## Two coaching decisions

Across 821 regular-season games in 2021–26, 621 qualifying points began with 1–10 seconds left. The clearest change was on the pulling side. A team leader in huck catches appeared in 345 of those 621 sevens (55.6%), compared with 3,172 of 23,269 (13.6%) with over a minute left. Giving each late start its own comparison from the same team's other pulls in that game puts the baseline at 14.6%. The direction held in 25 of 27 franchises. Some clubs had only two or three late pulls.

The receiving side already fielded many of its deep throwers. A leader in completed hucks thrown appeared on 73.4% of starts with over a minute and 76.2% with 1–10 seconds left. A huck was recorded on the first possession of 36.8% and 52.8% of those starts, respectively. Plenty of short points ended without a goal. Restricting the sample to scoring plays would remove 551 of the 621 short starts.

- **Jacob Fairfax, Flyers.** In games where he started at least one point, he opened on defense on 10 of 1,124 pulls with over a minute left and 33 of 35 with 1–10 seconds left. Using all team games gives 10 of 1,201 and 33 of 37.
- **Sam VanDusen, Pittsburgh and Colorado.** In games with a recorded start, he opened on offense on 40 of 401 receives with over a minute left and 9 of 12 with 1–10 seconds left. He qualified as a D-line specialist on all nine short starts and attempted five hucks on the opening possessions.

### One game, two uses of Fairfax

On August 7, 2021, Raleigh pulled to New York down 13–12 with eight seconds left in the second quarter. Fairfax blocked Jack Williams' deep throw into the end zone. At 23–23 in double overtime, Raleigh started seven D-line specialists. Fairfax entered at Raleigh's timeout after New York turned it over. New York eventually scored. The two opening lineups tell different stories even within one game.

The [paired event streams](../break_runs/artifacts/historical_raw/2021-08-07-RAL-NY.json) identify Raleigh's start and block at away indices 210 and 212 and Williams' throw at home index 218. Away indices 479–484 show the double-overtime start, New York timeout, Raleigh's first gain and its timeout. Indices start at zero. The blocks export confirms the defender.

## Which table to use

- [Team lineups](team_lineups.csv) covers 27 franchise IDs, with each franchise's most recent name. Select 2021-26 or the 2026 subset, then the team, clock and starting side. Each row gives average players per seven, rates, counts and a histogram of zero to seven crossovers. Both combines the two sides, so the league total counts two sevens per point. An empty rate means no eligible lineup. A rate of zero means eligible lineups were observed. The receiving team's first-possession columns apply only in regulation.
- [Player usage](player_usage.csv) lists everyone with a qualifying 1–10 second start. Each eligible denominator counts the team's starts on that side and clock in games where the player started at least one regulation point on either side. This approximates availability. Roles can change by season. The huck counts include opening-possession attempts by short-clock receiving starters. [Flyers starts](fairfax_starts.csv) also includes games with no Fairfax appearances.
- [Universe points](universe_points.csv), [opening players](universe_players.csv) and [substitutions](universe_changes.csv) separate opening decisions from later changes. Of 17 pulling teams, 11 gained possession and seven of those changed at least one player at their own timeout after the first gain. A change from the prior line counts entering players relative to the immediately preceding seven. The column for changes from the opening compares to the pull.
- [After a break](after_breaks.csv) uses the presentation's comparison after exactly one break. A change counts new players relative to the seven that ended the previous point. The main rows exclude linked timeouts. The second cut includes them. Fraction is the frequency of that substitution choice. Hold rate is the share of those starts on which the receiving team scored.
- [Validation and sensitivity checks](checks.json) include alternative clocks, within-game comparisons, a narrower role definition using only starts above 60 seconds, quarters 1–3, close fourth quarters, and points without timeouts.

## Counting rules

The regulation sample starts from the break-run project's 35,040 points in quarters 1–4. Both teams must record a valid seven and the same positive time remaining, and at least one side must record action. This gives 25,818 points. Use the clock at the start of the point, even if a substitution comes later. A possession that started earlier and continued into the last ten seconds stays in its original group. The time bands are descriptive. They do not imply a single possible throw or equal stakes. Only 35 of the 621 shortest starts were in a fourth quarter tied or within one goal.

Under [UFA rule 5.4.3](https://watchufa.com/sites/default/files/UFA%20Rule%20Book%202026.pdf#page=13), a second overtime ends with the first goal. The [2022 rules](https://watchufa.com/sites/default/files/AUDLRuleBookv2022.pdf#page=13) use the same distinction. The 17 verified double-overtime points cover 16 franchises and include two playoff games. The first overtime is timed. Every opening lineup was checked against the first throw. The small samples make individual games more informative than franchise rankings.

For each player, use the team's valid starting sevens in **other regular-season games that season**. With at least 20 starts, a player who receives on at least 70% is an O-line specialist. A share of at most 30% is D-line. Other players are mixed, with fewer than 20 labeled unknown. A crossover is a D specialist receiving or an O specialist pulling. Roles are retrospective. Mixed and unknown players keep their own categories.

A huck travels more than 40 yards in a straight line and advances more than 30 yards. Team leaders are ranked separately by completed hucks thrown and caught in other games that season, on regulation points starting above 60 seconds. Ties count, including ties at third place in the top-three measures. The pair measure needs two distinct players. Throws and catches measure usage. They cannot show vertical leap, contested catch ability, the intended target of a turnover, coaching intent or the causal effect of a substitution.

## Comparison with Minnesota

After a first break in the linked 2026 sample without timeouts, Minnesota held on 15 of 15 full changes, Madison on 17 of 21 and Colorado on 7 of 22. All 21 Madison replacement lines had four or more D specialists. Only one of Colorado's 22 did. Over six seasons Madison held on 110 of 145 full changes and Minnesota on 75 of 101. Lineup composition, opposition and situations differ, so these are descriptive examples.

## Reproduce

Run `.venv/bin/python -B research/late_clock_lineups/analyze_lineups.py` from the repository root. The analysis uses the existing break-run decision and point files, paired historical and 2026 event streams, and the local 2026-10-12 database export. The event streams govern huck attribution. Two May 2025 Oakland games differ in the throws export. Substituting that export changes 44 leader flags and none of the 1–10 second flags. See the checks for coverage, clock sensitivity and the excluded duplicate quarter marker.

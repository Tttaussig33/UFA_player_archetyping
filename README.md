# Break runs in professional ultimate frisbee

**What contributes to multiple breaks in a row?** This study follows 821 Ultimate Frisbee Association regular-season games from 2021 through 2026. A *break* occurs when the team that starts on defense scores. A *hold* occurs when the team that started on offense scores.

**[Read the break-run study guide](Break_Runs/README.md)** · [Season results](Break_Runs/break_rates.csv) · [Lineup results](Break_Runs/substitutions.csv) · [Analysis code](research/break_runs/README.md)

## Why are repeat breaks more common?

In all six seasons, the defense was more likely to score after it had just earned a break. Two parts of the point contributed to the difference. The offense turned the disc over more often, and the defense was more likely to score once it gained possession.

| Outcome | No preceding break | After one break |
|---|---:|---:|
| Offense turns the disc over at least once | 38.2% | 43.7% |
| Defense scores given a turnover | 64.7% | 71.6% |
| **Defense scores overall** | **24.7%** (4,973 / 20,154) | **31.3%** (1,255 / 4,007) |

The difference in break rates was **6.6 percentage points** (95% confidence interval 5.0 to 8.3). This comparison alone cannot establish a momentum effect.

## Who plays the next point?

After a first break, the offense’s estimated scoring rate was 69.1% when all seven players returned, 66.5% when one to six were replaced and 59.3% after a full change. We compared the choices under the same team and game conditions. The largest differences came on clean holds, when the offense scored without a turnover. The [lineup analysis](Break_Runs/README.md#offensive-substitutions-and-team-depth) examines workload and depth. No exact substitution count emerged as best.

The paper is distributed separately. The study guide connects each result to its supporting data and code.

---

[Earlier work on player archetypes, throwing profiles and completion probability](research/earlier_work/README.md)

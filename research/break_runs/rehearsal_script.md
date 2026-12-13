# UFA Player Substitution Analysis

Eight-minute rehearsal. The 12-second pull plays on slide 2. Slide 7, Break Rates by Season, is hidden and excluded from the timing.

## 1. UFA Player Substitution Analysis (0:00–0:20)

Imagine you’re coaching an ultimate team. Your seven players just gave up a goal. Do you send the same seven back out, swap a few players, or replace the whole line? Before we look at the numbers, watch how the next point begins.

*Pause briefly after the three choices.*

## 2. The Pull (0:20–1:00)

Watch the team in dark jerseys at the far end. Boston is about to throw the disc to New York, in white.

That opening throw is called a pull. Boston throws it and runs downfield to defend. New York gets the first chance to score. After every goal, the team that scored pulls to its opponent.

*After “in white,” press the clicker once to play the 12-second video. Press it again to move to Introduction when you finish.*

## 3. Introduction (1:00–2:05)

In ultimate, seven players pass the disc upfield. You score one goal when a teammate catches a pass in the end zone. An incomplete pass gives the other team possession.

The table names the two lines by how they start the point. New York received the pull, so its seven started on offense. If they score, it’s a hold. Boston threw the pull and started on defense. If Boston wins the disc and scores, it’s a break. New York would receive all over again. Two breaks in a row means Boston has done that twice.

How often does one break turn into two? Which factors are significantly related to giving up another break? And which lineup choices give a coach the best chance to stop that run? Those are the questions behind this project.

*Move from the O-line row to the D-line row, then to the goals.*

## 4. Factors (2:05–3:05)

Picture two versions of the same score. In one, your offense has just given up its first break. In the other, it has given up two in a row. In both cases you’re about to receive the pull, but you might look at the players on your sideline differently.

Then there’s workload. A dropped first pass and a quick goal can end a point in seconds. A point with several turnovers can leave the same seven players on the field for minutes. I use point length, throws and changes of possession to capture that difference.

I also account for who’s playing, the score and the clock. Wind matters because a team that breaks going upwind gets to attack downwind on the next point.

*Start with one break versus two. Use the quick point and the long point to explain workload.*

## 5. Data (3:05–4:05)

I used point records from 821 regular-season games from 2021 through 2026. I followed the same team as long as its break run continued. I stopped counting at the end of a quarter, a gap in the records or a recorded timeout.

Here’s what that looks like in 2026. For the first bar, the defense came into the point with no break going. It scored on about 27 out of 100 chances. For the second bar, it had already scored one break and had another opportunity. Now it scored on about 37 out of 100 chances.

That difference was statistically significant. It tells us why the next point deserves attention. The offense has just been broken and faces another pull. What choice does its coach actually have?

*Point to each bar as you describe who was eligible for it.*

## 6. Potential Decisions (4:05–4:55)

For the team that gave up the break, I compare the seven who finished the last point with the seven who start the next one. Each new player counts as one change.

With zero changes, the coach sends everyone back out. One to three changes keeps most of the line together. Four to six leaves one to three players on the field. Seven is a complete line change. For example, if two players come off and two new players come on, that counts as two changes.

Then I check whether the receiving team scored the next point. That gives us a common outcome for all four choices.

*Use the two-player swap as the example. Go directly to Substitution Results.*

## 8. Substitution Results (4:55–6:30)

The results cover 2,475 next points in 467 games. Each came after the offense gave up one break or two in a row. The baseline is sending the same seven offensive players back out. Every row compares one choice with that baseline.

Start with the bottom row. For every hundred comparable points, the model estimated about eleven fewer goals for an offense that changed all seven players. That’s an 11.1 percentage-point difference, and it was statistically significant in the main model. The adjustment accounts for the teams, the score and clock, wind, the previous point’s workload and how many breaks the team had given up.

Now look at the middle rows. One to three changes came out about one goal higher per hundred. Four to six came out about two and a half lower. Neither difference was statistically significant. We can’t pick a best partial change from those numbers.

A coach might replace all seven because players are exhausted or to get a particular matchup. We only observe the lineup the coach chose. That’s why I describe this as an association.

*Read the full-change row first and explain the unit as goals per hundred comparable points.*

## 9. Conclusion (6:30–7:15)

To come back to the opening question, the most consistent difference was between changing the entire line and changing one to three players. The offense scored less often with a full change. That comparison held up even when I changed how I accounted for weather and team identity.

Keeping some continuity looks worth considering. The evidence is less precise about whether a coach should keep everyone or replace two, three or four. It gives us a reason to look more closely at who’s on the field and what happened before the change.

*Answer the coaching question, then pause before introducing the next tests.*

## 10. Future Work (7:15–8:00)

First, I want to match the wind at the stadium to the end the offense was actually attacking. Then we can compare lineup choices going upwind and downwind.

Second, I’d add individual player ratings on both sides of the disc. Bringing on two strong offensive players is a different decision depending on the defenders they face.

Finally, I’d bring timeout situations into the comparison. A timeout during the previous point and one between points can both give players a rest, but at different moments. I’d check who starts the next point and how often that lineup scores. Thank you.

*Close with the follow-up questions on direction, player ratings and timeout timing.*

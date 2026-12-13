-- Read-only ShownSpace export through DBeaver, December 7, 2026.
-- source_event_json is stored as text; parse each event string after export.
SELECT "GameID" AS game_id,
  jsonb_build_object('data', jsonb_build_object(
    'homeEvents', jsonb_agg(source_event_json ORDER BY source_side_idx)
      FILTER (WHERE source_side='home'),
    'awayEvents', jsonb_agg(source_event_json ORDER BY source_side_idx)
      FILTER (WHERE source_side='away')
  ))::text AS game_json,
  count(*) AS event_count,
  count(*) - count(DISTINCT (source_side, source_side_idx)) AS duplicate_side_indices
FROM prod.game_events_raw
WHERE left("GameID",4) BETWEEN '2021' AND '2025'
GROUP BY "GameID" ORDER BY "GameID";

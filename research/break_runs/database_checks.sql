-- Read-only inspection executed in the user's existing DBeaver connection,
-- December 6, 2026, America/New_York. No production changes.
SELECT table_schema, table_name,
       string_agg(column_name, ', ' ORDER BY ordinal_position) AS fields
FROM information_schema.columns
WHERE table_schema IN ('prod','dd_metrics','public')
  AND (table_name ~* '(point|lineup|event|game|timeout|weather)'
       OR column_name ~* '(wind|direction|lineup|timeout|onfield|on_field)')
GROUP BY 1,2 ORDER BY 1,2;

SELECT column_name, data_type FROM information_schema.columns
WHERE table_schema='prod' AND table_name='game_events_raw'
ORDER BY ordinal_position;

SELECT left("GameID",4) season, count(*) events,
       count(DISTINCT "GameID") games,
       count(*) FILTER (WHERE source_event_type IN (1,2)) point_starts,
       count(*) FILTER (WHERE source_event_type IN (3,5)) timeout_markers
FROM prod.game_events_raw GROUP BY 1 ORDER BY 1;

SELECT key, count(*) rows_with_key
FROM prod.game_events_raw r
CROSS JOIN LATERAL jsonb_object_keys(r.source_event_json::jsonb) AS key
WHERE left("GameID",4)='2026' GROUP BY key ORDER BY key;

"""Import a read-only DBeaver CSV export, retaining original bytes and hashes."""
from pathlib import Path
from collections import Counter
import csv
import gzip
import json
import sys
from analyze import HERE, dump, sha


def main(source):
    csv.field_size_limit(100_000_000)
    out = HERE / 'artifacts/historical_raw'
    out.mkdir(parents=True, exist_ok=True)
    receipt, games, events = {}, Counter(), Counter()
    with Path(source).open() as f:
        for row in csv.DictReader(f):
            gid = row['game_id']
            assert gid not in receipt and '/' not in gid
            assert int(row['duplicate_side_indices']) == 0, gid
            value = json.loads(row['game_json'])
            for side in ('homeEvents', 'awayEvents'):
                raw = value['data'][side]
                assert isinstance(raw, list) and raw, (gid, side)
                value['data'][side] = [json.loads(e) if isinstance(e, str) else e for e in raw]
                assert all(isinstance(e, dict) and isinstance(e.get('type'), int) for e in value['data'][side])
            n = sum(len(value['data'][s]) for s in ('homeEvents', 'awayEvents'))
            assert n == int(row['event_count']), gid
            target = out / (gid + '.json')
            target.write_text(json.dumps(value, separators=(',', ':')) + '\n')
            receipt[gid] = {'sha256': sha(target), 'events': n, 'source': 'prod.game_events_raw',
                            'capture_date': '2026-12-07', 'method': 'DBeaver read-only SELECT, ordered by source_side_idx'}
            games[gid[:4]] += 1
            events[gid[:4]] += n
    expected_games = {'2021':134,'2022':160,'2023':155,'2024':155,'2025':155}
    expected_events = {'2021':106354,'2022':126390,'2023':123190,'2024':123746,'2025':123291}
    assert dict(games) == expected_games and dict(events) == expected_events
    dump(out / 'source_receipt.json', receipt)
    compressed = out / 'source_export.csv.gz'
    with gzip.open(compressed, 'wb') as f:
        f.write(Path(source).read_bytes())
    summary = {'date':'2026-12-07','relation':'prod.game_events_raw','query':'historical_export.sql',
               'query_sha256':sha(HERE/'historical_export.sql'),'export_sha256':sha(source),
               'compressed_export_sha256':sha(compressed),'games_by_season':dict(games),
               'events_by_season':dict(events),'duplicate_side_indices':0,'parsed_game_count':len(receipt),
               'note':'DBeaver displayed a SQL-parser error after fetching; the exported CSV was independently parsed in full and reconciled to every season game/event total. No truncation or duplicate game IDs found.'}
    dump(HERE / 'historical_source_receipt.json', summary)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]))

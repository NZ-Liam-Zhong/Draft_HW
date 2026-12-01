import csv, json, os, collections, sys
rows = list(csv.DictReader(open('/home/test/Desktop/frozen1000_paths.csv')))
pairs = collections.defaultdict(list)
for r in rows:
    p = r['path']
    f = os.path.join(p, 'doab/task_rss.json') if r['scene_id'].startswith('eval_') else os.path.join(p, 'twin/task.json')
    try: t = json.load(open(f))
    except Exception: continue
    for i, c in enumerate((t.get('success') or {}).get('checks') or []):
        if isinstance(c, dict):
            for k, v in (c.get('args') or {}).items():
                pairs[(c.get('measure'), k)].append((r['scene_id'], i, json.dumps(v)[:60]))
# eval package tasks from the l4d audit copy are added separately
json.dump({f"{m}|{k}": v for (m, k), v in pairs.items()}, open('argpairs.json', 'w'))
print(len(pairs))

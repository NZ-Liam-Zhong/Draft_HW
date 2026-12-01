import csv, json, re, sys, collections, os
src = open(sys.argv[1]).read()
lits = set(re.findall(r'"([a-z_][a-z0-9_]*)"', src))
pre = {k for k in ("a_point", "b_point", "a_local", "b_local")}
PA = re.compile(r"(^|_)(pt|pts|point|points|offset|offsets|local|landmark|anchor)(_|$)|point|offset|landmark")
POINT = {"point", "point_a", "point_b", "a_points", "b_points", "a_offset", "b_offset", "local_axis", "surface_offset_a", "surface_offset_b"}
rows = list(csv.DictReader(open('/home/test/Desktop/frozen1000_paths.csv')))
hits = collections.defaultdict(list); nt = 0; missing = []
for r in rows:
    p = r['path']
    f = os.path.join(p, 'doab/task_rss.json') if r['scene_id'].startswith('eval_') else os.path.join(p, 'twin/task.json')
    try:
        t = json.load(open(f))
    except Exception:
        missing.append(r['scene_id']); continue
    nt += 1
    for i, c in enumerate((t.get('success') or {}).get('checks') or []):
        if not isinstance(c, dict): continue
        for k in (c.get('args') or {}):
            kind = None
            if k in pre:
                kind = 'alias (J+ accepts)'
            elif PA.search(k) and k not in POINT:
                kind = 'point-like, unknown -> K refuses'
            elif k not in lits:
                kind = 'unknown key (never read)'
            if kind:
                hits[(c.get('measure'), k, kind)].append(f"{r['scene_id']}#c{i}")
print('tasks read', nt, 'missing', len(missing))
for (m, k, kind), v in sorted(hits.items(), key=lambda x: -len(x[1])):
    print(f"{len(v):4d} {m}.{k} [{kind}]: {', '.join(v[:12])}{' ...' if len(v) > 12 else ''}")
json.dump({f"{m}.{k}|{kind}": v for (m, k, kind), v in hits.items()}, open('argscan2_hits.json', 'w'), indent=1)
open('argscan2_missing.txt', 'w').write('\n'.join(missing))

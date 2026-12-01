import csv, json, os, collections, sys, gzip, glob
KNOWN = {"ranges", "xy_ranges", "z_range", "frame", "compartments", "any_of", "ordinal", "view_frame", "view_right_world", "point"}
def regions(args):
    out = []
    for k in ("b", "region"):
        v = args.get(k)
        if isinstance(v, dict):
            out.append((k, v))
            for c in v.get("compartments") or []:
                if isinstance(c, dict): out.append((k + ".compartment", c))
            for c in v.get("any_of") or []:
                if isinstance(c, dict): out.append((k + ".any_of", c))
        elif isinstance(v, list):
            out += [(k + "[]", c) for c in v if isinstance(c, dict)]
    return out
hits = collections.defaultdict(list)
def scan(sid, t):
    for i, c in enumerate((t.get("success") or {}).get("checks") or []):
        if not isinstance(c, dict): continue
        for where, r in regions(c.get("args") or {}):
            for k, v in r.items():
                if k not in KNOWN:
                    hits[k].append((sid, i, where, json.dumps(v)[:60]))
for r in csv.DictReader(open('/home/test/Desktop/frozen1000_paths.csv')):
    if r['scene_id'].startswith('eval_'): continue
    try: t = json.load(open(os.path.join(r['path'], 'twin/task.json')))
    except Exception: continue
    scan(r['scene_id'], t)
json.dump(hits, open('regionscan_rss.json', 'w'))
print(len(hits))
for k, v in sorted(hits.items(), key=lambda x: -len(x[1])): print(len(v), k, len({s for s, *_ in v}), v[0])

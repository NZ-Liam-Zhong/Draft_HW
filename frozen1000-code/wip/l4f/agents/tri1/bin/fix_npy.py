#!/usr/bin/env python3
"""fix_npy.py <sid>: fetch goal deformable_points files missing next to the goal (search fixes_staged/<staged>/ in bucket_ls)."""
import json, os, sys, subprocess
sid = sys.argv[1]; R = f'/tmp/tri1/runs/{sid}'; a = json.load(open(f'{R}/assembled.json'))
g = json.load(open(a['goal'])); gd = os.path.dirname(a['goal'])
L = open('/tmp/tri1/bucket_ls.txt').read().split('\n'); miss = []
for k, v in (g.get('deformable_points') or {}).items():
    f = v.get('file')
    if f and not os.path.exists(os.path.join(gd, f)):
        c = [l for l in L if f'/fixes_staged/{a.get("staged", sid)}/' in l and l.endswith('/' + f)]
        if c:
            subprocess.run(['gsutil', '-q', 'cp', sorted(c, key=len)[0], os.path.join(gd, f)]); miss.append((f, c[0][-70:]))
        else: miss.append((f, 'NOT FOUND'))
print(sid, miss)

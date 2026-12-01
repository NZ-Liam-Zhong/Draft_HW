import sys, json
for l in sys.stdin:
    r = json.loads(l); b, d = r.get('base'), r.get('dev')
    f = lambda x: None if not x else (f"{x['n_pass']}/{x['n']}", 'st' if x['stable'] else 'UNST', 'gok' if x['deformable_goal_ok'] else ('gNO' if x['deformable_goal_ok'] is False else '-'), x['collapsed'], x['tet_vol'] and {k: v for k, v in list(x['tet_vol'].items())[:3]}, x['failing'][:3], x['moved20'])
    print(r['sid'][:58], r.get('verdict'), '\n   B', f(b), '\n   D', f(d))

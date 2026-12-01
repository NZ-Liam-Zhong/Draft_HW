import json, sys, os
sys.path.insert(0, '/home/test/frozen1000-code/isaac_doab')
import doab_eval as D
W = sys.argv[1]
def norm(m, a):
    a = dict(a)
    if m == 'height' and a.get('frame') == 'world' and not a.get('b'):
        a.pop('frame'); a['_world_z'] = True
    return a
def chk(c, where, errs, names):
    m = c.get('measure'); a = c.get('args') or {}
    if not m or str(m).startswith('NEEDS'): errs.append((where, 'measure', m)); return
    if c.get('op') not in D.OPS: errs.append((where, 'op', c.get('op')))
    na = norm(m, a)
    bad = D.unknown_args(m, na) + D.unknown_region_keys(na)
    if bad: errs.append((where, m, bad))
    if m in ('count', 'fraction'):
        names |= D.v3_check_names(c)
        sub = a.get('check') or {}
        if sub.get('measure') not in D.COUNT_SUB_MEASURES: errs.append((where, 'sub', sub.get('measure')))
        chk({**sub, 'args': sub.get('args') or {}}, where + '.check', errs, names)
        try:
            if 'prefix' not in a and 'match' not in a: D.v3_group(a, {})
        except ValueError as e: errs.append((where, 'group', str(e)))
    else:
        for k in ('a', 'b'):
            if isinstance(a.get(k), str): names.add(a[k])
    for k in ('b',):
        for r in (a.get(k) if isinstance(a.get(k), list) else [a.get(k)]):
            if isinstance(r, dict) and isinstance(r.get('frame'), str): names.add(r['frame'])
for s in sorted(os.listdir(W)):
    f = f'{W}/{s}/task.json'
    if not os.path.isfile(f): continue
    t = json.load(open(f)); errs = []; names = set()
    for i, c in enumerate(t['success']['checks']):
        chk(c, f'core{i}', errs, names)
        if c.get('tier') != 'CORE': errs.append((f'core{i}', 'tier', c.get('tier')))
    for i, c in enumerate(t.get('detail_checks', [])):
        if c.get('tier') not in ('DETAIL', None): errs.append((f'det{i}', 'tier', c.get('tier')))
        chk(c, f'det{i}', errs, set())
    print(s[:45], 'core', len(t['success']['checks']), 'detail', len(t.get('detail_checks', [])), 'ERR', errs or 'none')
    print('   names', sorted(n for n in names if not n.startswith('blue_bead_'))[:30])

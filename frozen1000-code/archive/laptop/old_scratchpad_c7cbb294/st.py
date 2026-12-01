import json, sys, os
for d in sys.argv[1:]:
    out = [d.replace('/opt/rss/rodfix/', '')[:70]]
    f = os.path.join(d, 'isaac_check.json')
    if os.path.exists(f):
        c = json.load(open(f))
        out.append(f"isaac ok={c.get('ok')} {c.get('tolerance')} fin={c.get('finite')} nb={c.get('rigid_bodies_in_stage')} over={c.get('n_bodies_over_rest_tol')} drift={c.get('max_rest_drift_m') or 0:.4f} rope={c.get('max_rope_drift_m') or 0:.4f}")
        out.append(str([(x['prim'].split('/')[-1], x['lowest_point_drop_m']) for x in c.get('deformables', []) if not x['lowest_point_drop_m'] < 0.03]))
        if c.get('error'): out.append(c['error'][:200])
        if c.get('rest_failures'): out.append(str(c['rest_failures'][:4]))
    for g in ('roundtrip', 'grain_check', 'validation'):
        f = os.path.join(d, g + '.json')
        if os.path.exists(f):
            c = json.load(open(f))
            out.append(f"{g}={c.get('ok')}" + (f" err={str(c.get('error'))[:150]}" if c.get('error') else '')
                       + (f" drift={c.get('max_rest_drift_m')}" if g == 'roundtrip' else ''))
    print(' | '.join(out))

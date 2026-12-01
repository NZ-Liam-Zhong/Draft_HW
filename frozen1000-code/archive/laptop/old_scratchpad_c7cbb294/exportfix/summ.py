import json, sys
d = sys.argv[1]
for n in ('validation','roundtrip'):
    try: print(n, json.load(open(f'{d}/{n}.json')).get('ok'))
    except Exception as e: print(n, 'missing', e)
try: c = json.load(open(d + '/isaac_check.json'))
except Exception as e: print('NO ISAAC REPORT', e); sys.exit()
print('ISAAC', 'PASS' if c.get('ok') else 'FAIL', c.get('tolerance'), 'strict', c.get('strict_ok'), 'mech', c.get('mechanisms_ok'), 'rigid', c.get('rigid_ok'), 'def', c.get('deformables_ok'), 'maxdrift', round(1000*(c.get('max_rest_drift_m') or 0),2))
for r in (c.get('worst_drift') or [])[:5]: print('  drift', r['body'], round(r['drift_m']*1000,2), 'mm')
for r in (c.get('rest_failures') or [])[:8]: print('  rigid FAIL', r['body'], round(r['drift_m']*1000,1), 'mm')
for x in c.get('deformables') or []:
    print('  soft', x['prim'].split('/')[-1], 'motion', round(1000*(x.get('max_point_motion_m') or 0)), 'mm drop', round(1000*(x.get('lowest_point_drop_m') or 0)), 'finite', x.get('finite'))
for m in c.get('mechanisms') or []:
    print('  mech', m.get('name'), m.get('ok'), round(1000*(m.get('rest_relative_motion_m') or 0),3), 'mm', (m.get('errors') or [''])[0][:100] if m.get('errors') else '')

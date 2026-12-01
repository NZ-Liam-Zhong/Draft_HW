import json,sys
for p in sys.argv[1:]:
    d=json.load(open(p))
    s=[m for m in d['mechanisms'] if m['type']=='seal' and m.get('enabled_states_t0')]
    print(p.split('/')[-2], 'ok',d['ok'],d['tolerance'],'mech_ok',d['mechanisms_ok'],'brk',len(d.get('joint_break_events') or []), d.get('joint_break_events_unavailable',''))
    print('  ', ' '.join(f"{m['name']}:{m['rest_relative_motion_m']*1e3:.2f}mm/{m['rest_relative_rotation_rad']:.3f}{'' if m['held_at_rest'] else '*'}" for m in s))
    o=[m for m in d['mechanisms'] if m['type']!='seal']
    if o: print('   other:', ' '.join(f"{m['name']}({m['type']}):{m.get('rest_relative_motion_m',0)*1e3:.2f}mm ok={m['ok']}" for m in o))
    print('   rigid_ok',d.get('rigid_ok'),'deform_ok',d.get('deformables_ok'),'max_rest_drift',d.get('max_rest_drift_m'),'rest_fail',len(d.get('rest_failures',[])))

import json,sys,os
for line in open(sys.argv[1]):
    s=line.split('/')[0]
    try: d=json.load(open(f'{s}/isaac/isaac_check.json'))
    except Exception as e: print(s,'NOCHECK');continue
    seals=[m for m in d.get('mechanisms',[]) if m.get('type')=='seal']
    joined=[m for m in seals if m.get('enabled_states_t0')]
    bad=[m for m in joined if not m.get('held_at_rest',True)]
    mx=max([m.get('rest_relative_motion_m',0) for m in joined],default=0)
    mr=max([m.get('rest_relative_rotation_rad',0) for m in joined],default=0)
    other=[m['name'] for m in d.get('mechanisms',[]) if not m.get('ok') and m.get('type')!='seal']
    print(f"{s[:60]:60s} ok={d.get('ok')!s:5} tol={d.get('tolerance')!s:8} mech_ok={d.get('mechanisms_ok')!s:5} seals={len(seals)} joined={len(joined)} slip={len(bad)} max={mx*1e3:.2f}mm/{mr:.3f}rad other_bad={other} brk={len(d.get('joint_break_events') or [])}")

import json,sys,os
D=sys.argv[1]
def short(o,n=160):
    s=json.dumps(o,separators=(',',':')); return s if len(s)<=n else s[:n]+'..'
for sid in open(sys.argv[2]).read().split():
    p=f"{D}/{sid}"
    try: t=json.load(open(f"{p}/task.json"))
    except Exception as e: print(f"### {sid}\n  NO TASK {e}"); continue
    try: r=json.load(open(f"{p}/rs.json"))
    except Exception: r={}
    l1=r.get('level1') or {}
    print(f"### {sid}\n  verdict {r.get('verdict')} frac {r.get('pass_frac')} L1ctl {l1.get('pass')} stable {l1.get('stable')} fc {r.get('failing_checks')} goal_from {(r.get('source') or {}).get('goal_from')}")
    print("  INSTR:", (t.get('instruction') or t.get('task') or '')[:300].replace('\n',' '))
    nm=t.get('not_modelled'); 
    if nm: print("  NM:", short(nm,200))
    mm={m.get('i'):m for m in (l1.get('margins') or [])}
    for i,c in enumerate((t.get('success') or {}).get('checks',[])):
        m=mm.get(i,{})
        print(f"  C{i} {short({k:c[k] for k in c if k not in ('note',)},260)}")
        if c.get('note'): print(f"     note: {c['note'][:200]}")
        if m: print(f"     ctl value {m.get('value')} thr {m.get('threshold')} margin {m.get('margin')} pass {m.get('pass')}")
    ctl=r.get('control') or {}
    if ctl.get('failing'): print("  b0 failing:", short(ctl.get('failing'),300))
    for tr in (r.get('trials') or [])[:12]:
        if tr.get('trial')!='b0' and not tr.get('pass'):
            mx=max((tr.get('settled') or {}).items(), key=lambda kv:(kv[1] or {}).get('dp_mm',0) or 0, default=(None,{}))
            print(f"  {tr['trial']} FAIL {short(tr.get('failing'),200)} maxmove {mx[0]} {mx[1]}")

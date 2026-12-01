import csv,fcntl,os,tempfile
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
new=[("egoinfinity__8b05e381eb0b419486478931465e9359","parked-exporter(band-tension)","check_defect","PARKED (coordinator 2026-11-14, from fixer1s): L1 237/237 but Isaac check 30.04 mm > 30 mm (band pre-tension not exported). Re-check after fixer7 band-tension deploy, then stage. State: scratchpad/fx1s/STATE_1s.md"),
("raw_7543ceeac700","parked-exporter(crease)","check_defect","PARKED (coordinator 2026-11-14, from fixer1s): opened-carton goal scratchpad/r3/goal7543.py (goal_open/); re-run after fixer7 crease deploy. State: scratchpad/fx1s/STATE_1s.md"),
("GX011574_5ebbae78be99","parked-exporter(mpm-tray)","check_defect","PARKED (coordinator 2026-11-14, from fixer1s): grain pour; re-export after fixer7 MPM-tray coupling fix, then L1 with grain-L1 agent goal (a14f22e5519c4ca8a goals/GX011574/pins_in_bowl.json); then release agent moves it into Usable. State: scratchpad/fx1s/STATE_1s.md")]
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    ids={r['id'] for r in rows}
    for i,fam,fc,fd in new:
        if i in ids: print('exists',i); continue
        rows.append({'id':i,'family':fam,'failure_class':fc,'failure_detail':fd,'est_effort':'M','claimed_by':'fixer6'}); print('added',i)
    fd_,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd_,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q)

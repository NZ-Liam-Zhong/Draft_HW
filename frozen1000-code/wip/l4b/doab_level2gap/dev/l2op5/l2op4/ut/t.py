import json, math, operator, sys, types
from pathlib import Path
W=sys.argv[1]
src=open(W+"/l2c/level2.py").read()
a=src.index("# ------------------------------------------------------------------ Level 2 semantics")
b=src.index("class BudgetExceeded(BaseException):")
ns={"Path":Path}; exec(src[a:b], ns); L2Sem=ns["L2Sem"]
OPS={">=":operator.ge,">":operator.gt,"<=":operator.le,"<":operator.lt,"==":operator.eq}
def compare(v,op,t):
    if v is None: return None
    return bool(OPS[op](v,t))
de=types.SimpleNamespace(compare=compare)
def row(k,p,c,u): return {"key":k,"predicate":p,"clause":None,"check":c,"unscored":u}
def run(rows, scene, twin, T, dt=0.01):
    s=L2Sem(rows, scene, de, twin, dt); s.t0=0.5; n=0; t=0.0
    while t < T-1e-9:
        t+=dt; n+=1; scene.t=t; s.on_step(t,n)
    v=s.verdicts(); return [(r["predicate"], r.get("mode"), *v.get(id(r),(None,None,{"why":r.get("why")}))[:2]) for r in rows], v, rows
# ---------- GX011187 via its observer
t=json.load(open(W+"/tasks/GX011187_3a3f68cfc2e6.json"))
def gx_rows():
    U={"board_opened_and_propped":["history:maximum_since_reset","require_event"],"timer_set":["history:maximum_since_reset"],
       "timer_started":["history:maximum_after_timer_setting","require_event"],"closed_after_events":["history:current_after_events","require_events","support_joint","support_upper"]}
    return [row("level2_checks_fixer2",e["predicate"],e["check"],U[e["predicate"]]) for e in t["level2_checks_fixer2"]]
class GX:
    def __init__(s,traj): s.traj=traj; s.t=0
    def joint_position(s,a,j): return (s.traj(s.t)[j],{})
    def measure(s,c): return {"value": s.traj(s.t)[c["args"]["joint"]]}
def good(t):
    # open board, prop support, press minute, press start, then fold back (hold > 1 s)
    h = 0.0; b=0.0; m=0.0; st=0.0
    if 1<t<6: h=1.0
    # support angle to make foot_z ~0.010 and y in range: solve numerically below
    if 2<t<5.5: b=GOODB
    if 3<t<3.3: m=0.003
    if 4<t<4.3: st=0.003
    return {"board_hinge":h,"support_hinge":b,"minute_button":m,"start_button":st}
# find support b at h=1.0 giving propped
best=None
for i in range(1,3000):
    bb=i*0.001; h=1.0
    fz=.024+.270*math.sin(h)-.0112*math.cos(h)-.235*math.sin(h+bb); fy=-.155+.270*math.cos(h)+.0112*math.sin(h)-.235*math.cos(h+bb)
    if bb>.12 and abs(fz-.010)<.004 and -.132<fy<.144: best=bb; break
GOODB=best; print("propping support angle", best)
r,_,_=run(gx_rows(), GX(good), W+"/ut/twin_gx", 9.0); print("GX good", r)
r,_,_=run(gx_rows(), GX(lambda t: {"board_hinge":0.0,"support_hinge":0.0,"minute_button":0,"start_button":0}), W+"/ut/twin_gx", 9.0); print("GX idle", r)
def nostart(t): d=good(t); d["start_button"]=0.0; return d
r,v,rows=run(gx_rows(), GX(nostart), W+"/ut/twin_gx", 9.0); print("GX no start", r)
r,_,_=run(gx_rows(), GX(good), W+"/ut/none", 9.0); print("GX no observer", r)
# ---------- Video_8256 mechcount
t8=json.load(open(W+"/tasks/Video_8256a6813d4b.json"))
e=t8["level2_checks_fixer2"][0]
class MS:
    def __init__(s,f): s.f=f; s.t=0; s.mech={"cover_latch":{"type":"snap","break":{"from_state":"snapped","to_state":"separate"},"triggers":{"snap":{"from_state":"separate","to_state":"snapped"}}}}
    def measure(s,c): return {"value":s.f(s.t)}
for nm,f in [("open+resnap",lambda t:"separate" if 2<t<4 else "snapped"),("never opened",lambda t:"snapped"),("left open",lambda t:"separate" if t>2 else "snapped")]:
    r,v,_=run([row("level2_checks_fixer2",e["predicate"],e["check"],["min_breaks","min_snaps"])], MS(f), None, 6.0); print("8256",nm,r, [d.get("breaks") for d in [x[2] for x in v.values()]],[d.get("snaps") for d in [x[2] for x in v.values()]])
# ---------- EM1-0796 timescope (synthetic: values per check driven by a phase)
chk=[{"measure":"distance","args":{"a":"lid","time_scope":"any_past_interval"},"op":">=","value":0.06,"hold_s":0.2},
     {"measure":"height","args":{"a":"lid","time_scope":"any_past_interval_after_open"},"op":"<=","value":0.018,"hold_s":0.2},
     {"measure":"seat","args":{"a":"lid","time_scope":"terminal","require_open_then_place":True},"op":"<=","value":0.006,"hold_s":0.5}]
class TS:
    def __init__(s,f): s.f=f; s.t=0; s.mech={}
    def measure(s,c):
        v=s.f(s.t)[c["measure"]]; return {"value":v,"pass":compare(v,c["op"],c["value"])}
def ok796(t): return {"distance":0.1 if 1<t<3 else 0.0,"height":0.01 if 2<t<3 else 0.05,"seat":0.0 if t>4 or t<1 else 0.1}
def place_before_open(t): return {"distance":0.1 if 2<t<3 else 0.0,"height":0.01 if t<1.5 else 0.05,"seat":0.0 if t>4 or t<1 else 0.1}
def never(t): return {"distance":0.0,"height":0.01,"seat":0.0}
for nm,f in [("ok",ok796),("place before open",place_before_open),("never opened (start state)",never)]:
    rows=[row("level2_checks_fixer6b",f"c{i}",c,sorted(k for k in c["args"] if k in("time_scope","require_open_then_place"))) for i,c in enumerate(chk)]
    r,v,_=run(rows, TS(f), None, 6.0); print("796",nm,[(x[0],x[2]) for x in r])
# unknown key stays unscored
r,v,rows=run([row("k","p",{"measure":"distance","args":{"after":"x"},"op":"<","value":1},["after"])], TS(never), None, 1.0); print("after:", r, rows[0].get("why"))
# ---------- GX buttons resting pressed (Isaac export without return spring)
def pressed(t): d=good(t); d["minute_button"]=0.0024; d["start_button"]=0.0024; return d
r,v,rows=run(gx_rows(), GX(pressed), W+"/ut/twin_gx", 9.0); print("GX pressed-at-rest", [(x[0],x[2]) for x in r], [v[id(q)][2].get("start_trivial","")[:30] for q in rows])
# ---------- EM1-0770 after / ever_held
c770=[("lid_seated_and_held[0]",{"measure":"mech","args":{"a":"jar_lid_snap","history":"ever_held"},"op":"==","value":1,"hold_s":0.5},["history:ever_held"]),
      ("lid_seated_and_held[1]",{"measure":"seat","args":{"a":"wooden_lid","b":"lid_seat_region","history":"ever_held"},"op":">=","value":0.95,"hold_s":0.5},["history:ever_held"]),
      ("lid_returned",{"measure":"ret","args":{"a":"wooden_lid","b":"lid_return_region","after":"lid_seat_region"},"op":">=","value":0.95,"hold_s":0.5},["after"]),
      ("jar_upright",{"measure":"up","args":{"a":"glass_jar","after":"lid_seat_region"},"op":">=","value":0.98,"hold_s":0.5},["after"])]
def rt(t):  # start: lid returned, jar upright; 1-3 s seated; then returned again
    return {"mech":1 if 1<t<3 else 0,"seat":1.0 if 1<t<3 else 0.0,"ret":1.0 if (t<0.9 or t>4) else 0.0,"up":1.0}
def noseat(t): return {"mech":0,"seat":0.0,"ret":1.0,"up":1.0}
def seat_at_start(t): return {"mech":1 if t<3 else 0,"seat":1.0 if t<3 else 0.0,"ret":1.0 if t>4 else 0.0,"up":1.0}
for nm,f in [("roundtrip",rt),("never seated (start=end)",noseat),("seated only at start",seat_at_start)]:
    rows=[row("level2_checks_fixer2",p,c,u) for p,c,u in c770]
    r,v,_=run(rows, TS(f), None, 6.0); print("770",nm,[(x[0],x[2]) for x in r])
# ---------- checks-list expansion in level2.py main (string check)
import re
print("expand code present:", "one predicate, several checks" in src)

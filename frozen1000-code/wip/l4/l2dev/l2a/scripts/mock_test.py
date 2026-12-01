import math, sys, numpy as np
src = open(sys.argv[1]).read()
OB = [((-0.3, -0.3, 1.0), (0.1, 0.1, 1.2), "/root/Robots/left_arm/link6"),   # wrist overhang above the part
      ((-1, -1, 0.0), (1, 1, 0.74), "/root/Static/table")]
class Gr:
    def __init__(s): s.target_pos=(0.3,0.3,1.4); s.target_quat=(0,0,0,1); s.w=0.085; s.moves=[]
    def move_to(s,p,q=None,speed=None,wait=True): s.target_pos=tuple(p); s.target_quat=tuple(q or s.target_quat); s.moves.append((tuple(round(v,3) for v in p),))
    def open(s,width=0.085,wait=True): s.w=width; s.moves.append(("open",width))
    def width(s): return s.w
class W:
    def overlap(s,c,h,q=(0,0,0,1),ignore=()):
        R=Rm(q); ext=np.abs(R)@np.asarray(h); lo=np.asarray(c)-ext; hi=np.asarray(c)+ext
        return sorted(n for a,b,n in OB if np.all(hi>a) and np.all(lo<b) and not any(n.startswith(i) for i in ignore))
    def is_dynamic_collider(s,p): return False
    def run_until_done(s,*a,**k): return True
    def wait(s,*a): pass
ns={"PLAN":{"steps":[]},"world":W(),"log":print,"math":math,"STROKE":0.085,"grippers":[],"g":None,"yaw_quat":None,"quat_yaw_deg":lambda q:0.0}
exec(compile(src,"pl","exec"),ns); Rm=ns["Rm"]
gr=Gr(); tp=(-0.15,-0.1,0.78); tq=(0,0,0,1)
mv,how=ns["_free_plan"](gr,tp,tq,0.06,("/World/Doab",),(0,0,1)); print("top approach under overhang:",how, mv if mv is None else len(mv))
mv,how=ns["_free_plan"](gr,(0.2,0.2,0.78),tq,0.06,("/World/Doab",),(0,0,1)); print("free spot:",how,mv)
g2=Gr(); g2.target_pos=(-0.15,-0.1,0.84); print("escape:",ns["_escape_up"](g2,("/World/Doab",)), g2.moves)
# free_gripper_to raising
try: ns["free_gripper_to"](gr,(-0.15,-0.1,0.95),tq,0.06,("/World/Doab",)); print("moved",gr.moves[-3:])
except RuntimeError as e: print("raised:",e)

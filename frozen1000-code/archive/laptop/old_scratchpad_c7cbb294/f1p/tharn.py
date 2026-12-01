import sys,math,numpy as np
src=open(sys.argv[1]).read()
a=src.index("    for _it, _rs in (cfg.get(\"reshape\")"); b=src.index("        _lg: dict = {}",a)
body="\n".join(l[4:] for l in src[a:b].splitlines())
d=np.load(sys.argv[2])
class A:
    def __init__(s,v): s.v=v
    def Get(s): return s.v
class Prim:
    def GetAttribute(s,n): return A(d["rest"] if "rest" in n and "Tri" not in n else d["tri"].ravel())
class Pre:
    def deformable_of(s,n): return "/x"
    def deform_points(s,p): return d["pts"]
class St:
    def GetPrimAtPath(s,p): return Prim()
cfg={"reshape":{"band":{"mode":"roll","grid":[119,11],"pitch_m":float(sys.argv[3]),"r0_m":float(sys.argv[4])}}}
g=dict(np=np,math=math,cfg=cfg,pre=Pre(),stage=St(),a=type("a",(),{"start":False}),res={})
body=body.replace("raise RuntimeError(f\"reshape {_it}: roll stretches","print(f\"STRETCH");exec(body,g)
print({k:g[k] for k in ("_loop","_Ls")}, "edge ratio max %.4f min %.4f p95dev %.4f"%(g["_st"].max(),g["_st"].min(),np.percentile(abs(g["_st"]-1),95)),
 "turn gap min",g["_turn_min"],"Dout",2*g["_Rout"],"turns",(g["lo_"]+g["hi_"])/4/math.pi,"ext",np.ptp(g["_N"],0).round(4))
np.save("f1p/roll_test.npy",g["_N"])

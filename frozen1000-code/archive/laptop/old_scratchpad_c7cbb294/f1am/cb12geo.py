import json,numpy as np,math,sys
d0=sys.argv[1]; g=json.load(open(d0+"/ref_doab/goal.json")); t=json.load(open(d0+"/twin/task.json"))
pairs=[(c["args"]["a"],c["args"]["b"]) for c in t["success"]["checks"] if c["measure"]=="containment" and "wallet" in c["args"]["a"]]
for w,b in pairs:
    p=g["poses"][w]; q=p[3:]
    d=g["deformable_points"][b]; P=np.load(d0+"/ref_doab/"+d["file"]); c=P.mean(0); u,s,vt=np.linalg.svd(P[:,:2]-c[:2])
    print(w,b,np.round(p[:3],4),"q",np.round(q,3),"bagc",c.round(3),"ax",vt[0].round(3),"ext",np.ptp((P[:,:2]-c[:2])@vt[0]).round(3),np.ptp((P[:,:2]-c[:2])@vt[1]).round(3),np.ptp(P[:,2]).round(4))

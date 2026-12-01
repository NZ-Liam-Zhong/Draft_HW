import json,sys,numpy as np
from scipy.spatial.transform import Rotation as R
from scipy.spatial import cKDTree
run,goal=sys.argv[1],sys.argv[2]
g=json.load(open(goal)); cb=g["poses"]["cardboard_box"]; Rc=R.from_quat(cb[3:7]).as_matrix(); pc=np.array(cb[:3])
gdir=goal.rsplit("/",1)[0]
G=(np.load(gdir+"/pink_tube_points.npy")-pc)@Rc
F=(np.load(run+"/diag_final.npz")["pink_tube"]-pc)@Rc
lo=np.array([-0.06,-0.15,0.001]);hi=np.array([0.06,0.15,0.089])
out=~np.all((F>=lo)&(F<=hi),1); print("outside",out.sum(),"/",len(F), "frac in",1-out.mean())
print("final ext min",F.min(0).round(4),"max",F.max(0).round(4)); print("goal ext min",G.min(0).round(4),"max",G.max(0).round(4))
o=F[out]; print("outside pts: x",o[:,0].min().round(4) if len(o) else None, o[:,0].max().round(4) if len(o) else None,"y",o[:,1].min().round(4) if len(o) else None,o[:,1].max().round(4) if len(o) else None,"z",o[:,2].min().round(4) if len(o) else None, o[:,2].max().round(4) if len(o) else None)
dev=np.load("/tmp/g151_dev_c.npy"); tray=np.load("/tmp/g151_tray_c.npy")
print("min dist final->dev %.1f mm, ->tray %.1f mm"%(cKDTree(dev).query(F)[0].min()*1e3,cKDTree(tray).query(F)[0].min()*1e3))
# z profile along y for each leg
for nm,m in (("leg+x",F[:,0]>0.02),("leg-x",F[:,0]<-0.02),("mid",abs(F[:,0])<=0.02)):
    if m.sum()==0: continue
    P=F[m]; bins=np.linspace(-0.15,0.15,13)
    print(nm," ".join("%d:%.0f/%.0f"%(round(b*1000),P[(P[:,1]>=b)&(P[:,1]<b+0.025),2].max()*1000 if ((P[:,1]>=b)&(P[:,1]<b+0.025)).any() else -1, abs(P[(P[:,1]>=b)&(P[:,1]<b+0.025),0]).mean()*1000 if ((P[:,1]>=b)&(P[:,1]<b+0.025)).any() else -1) for b in bins[:-1]))

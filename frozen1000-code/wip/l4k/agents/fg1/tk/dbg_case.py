# dbg_case.py bundle twin goal_json packdir case_name bag_name : after apply_goal, film points vs case collider boxes (USD only, no sim)
import sys,json
from pathlib import Path
bundle,twin,goalf,packdir,case,bag=[sys.argv[i] for i in range(1,7)]
sys.path.insert(0,'/home/test/rss/isaac_doab')
import level1 as L1
app=L1.start_app(None)
import numpy as np
from pxr import Usd,UsdGeom,UsdPhysics
import doab_eval as de
bundle,twin=Path(bundle),Path(twin)
man=json.loads((bundle/'manifest.json').read_text())
info=de.load_twin_info(twin,bundle=bundle)
g=json.loads(Path(goalf).read_text()); g.pop('deformable_points',None)
st=L1.open_stage(bundle/man['stage'],False)
pre=de.Scene(bundle,twin,st,twin_info=info,physx=None,manifest=man)
gl=L1.apply_goal(st,man,g,pre)
print('JOINTS',json.dumps(gl.get('joints'),default=str)[:600]); print('ERR',gl.get('errors'))
P=np.concatenate([np.load(packdir+'/%s_points.npy'%b_) for b_ in bag.split(',')])
fp=pre.usd_pose(g and pre.body_of(case) if hasattr(pre,'body_of') else None) if False else None
xc=UsdGeom.XformCache()
root=None
for p in st.Traverse():
    if p.IsA(UsdGeom.Cube) and p.HasAPI(UsdPhysics.CollisionAPI):
        path=str(p.GetPath())
        if not path.startswith(sys.argv[7] if len(sys.argv)>7 else '/root/Robots/'): continue
        M=np.array(xc.GetLocalToWorldTransform(p)).T  # 4x4 column
        s=p.GetAttribute('size').Get()/2.0
        Minv=np.linalg.inv(M)
        L=(np.c_[P,np.ones(len(P))]@Minv.T)[:,:3]
        ins=np.where(np.all(np.abs(L)<s,axis=1))[0]
        c=M@np.array([0,0,0,1.0]); 
        ex=[np.linalg.norm(M[:3,i])*s for i in range(3)]
        print(path,'centre',np.round(c[:3],4),'half',np.round(ex,4),'film pts inside',len(ins),ins[:8])
app.close()

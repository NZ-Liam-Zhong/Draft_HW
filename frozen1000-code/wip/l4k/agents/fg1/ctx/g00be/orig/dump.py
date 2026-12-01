import sys,numpy as np
from pxr import Usd,UsdGeom
st=Usd.Stage.Open(sys.argv[1]); out=sys.argv[2]
bc=UsdGeom.BBoxCache(0,['default','proxy','render'])
for i in (1,2,3):
    p=st.GetPrimAtPath(f'/root/Deformables/bag_{i}')
    m=np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0))
    P=np.array(p.GetAttribute('points').Get()); W=P@m[:3,:3]+m[3,:3]
    np.save(f'{out}/bag_{i}_start.npy',W); np.save(f'{out}/bag_{i}_faces.npy',np.array(p.GetAttribute('faceVertexIndices').Get()))
    print('bag',i,len(W),W.min(0).round(4),W.max(0).round(4))
for path in ['/root/Robots/Asset','/root/Robots/Asset/base','/root/Robots/Asset/lid','/root/Robots/bin']:
    pr=st.GetPrimAtPath(path); r=bc.ComputeWorldBound(pr).ComputeAlignedRange()
    print(path,np.array(r.GetMin()).round(4),np.array(r.GetMax()).round(4), np.array(UsdGeom.Xformable(pr).ComputeLocalToWorldTransform(0))[3,:3].round(4))
for c in st.GetPrimAtPath('/root/Robots/bin').GetChildren(): print(' ',c.GetPath())

# binchk_ef6f.py <scene.usda>: world AABBs of bag_bin parts vs strip/liner/bag points
import sys
from pxr import Usd, UsdGeom
st=Usd.Stage.Open(sys.argv[1]); bc=UsdGeom.BBoxCache(Usd.TimeCode.Default(),['default','render','proxy'])
def bb(p):
    r=bc.ComputeWorldBound(p).ComputeAlignedRange(); return [round(v,4) for v in (*r.GetMin(),*r.GetMax())]
bins=[]
for p in st.Traverse():
    n=p.GetName(); path=str(p.GetPath())
    if p.IsA(UsdGeom.Gprim) and 'bag_bin' in path: bins.append((path,bb(p)))
    if p.IsA(UsdGeom.Gprim) and any(k==n for k in ('adhesive_strip','release_liner','plastic_bag')): print('OBJ',path,bb(p))
for path,b in bins: print('BIN',path,b)

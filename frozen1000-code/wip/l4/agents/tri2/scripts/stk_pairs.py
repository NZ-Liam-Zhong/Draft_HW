"""stk_pairs.py USDA MESHPATH: per overlapping component pair: rest dz, points dz, xy-matched vertex gaps (p10/median),
fraction of matched vertices whose vertical order is flipped vs rest (interpenetration), and min 3D distance."""
import sys, numpy as np
from pxr import Usd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
st = Usd.Stage.Open(sys.argv[1]); p = st.GetPrimAtPath(sys.argv[2])
P = np.array(p.GetAttribute("points").Get()); R = np.array(p.GetAttribute("omniphysics:restShapePoints").Get())
for a in p.GetAuthoredAttributes():
    n = a.GetName()
    if any(k in n.lower() for k in ("thick","rest_offset","restoffset","contactoffset","contact_offset","selfcoll","radius")): print("#", n, a.Get())
fc = p.GetAttribute("faceVertexCounts").Get(); idx = np.array(p.GetAttribute("faceVertexIndices").Get())
rows=[]; cols=[]; k=0
for c in fc:
    f = idx[k:k+c]; k += c; rows += list(f[:-1]); cols += list(f[1:])
n=len(P); nc, lab = connected_components(coo_matrix((np.ones(len(rows)),(rows,cols)),shape=(n,n)), directed=False)
comps=[np.where(lab==i)[0] for i in range(nc)]; comps=[c for c in comps if len(c)>=20]
print("# comps", len(comps), "verts", n)
# per-component tilt / z extent
allf=[]; mins=[]
for i in range(len(comps)):
    for j in range(i+1,len(comps)):
        ci,cj=comps[i],comps[j]
        a0,a1=P[ci,:2].min(0),P[ci,:2].max(0); b0,b1=P[cj,:2].min(0),P[cj,:2].max(0)
        ov=np.clip(np.minimum(a1,b1)-np.maximum(a0,b0),0,None).prod(); ar=min((a1-a0).prod(),(b1-b0).prod())
        if ar<=0 or ov/ar<0.5: continue
        rdz=abs(R[ci,2].mean()-R[cj,2].mean())
        if rdz<=0.0015: continue
        pdz=abs(P[ci,2].mean()-P[cj,2].mean())
        # xy-matched vertical gaps in points and rest
        t=cKDTree(P[cj,:2]); d,m=t.query(P[ci,:2]); sel=d<0.003
        tr=cKDTree(R[cj,:2]); dr,mr=tr.query(R[ci,:2])
        g=P[ci,2][sel]-P[cj,2][m[sel]]; gr=R[ci,2]-R[cj,2][mr]
        sgn=np.sign(np.median(gr)) or 1.0
        flip=float(np.mean(np.sign(g)!=sgn)) if sel.sum() else float('nan')
        mind=cKDTree(P[cj]).query(P[ci])[0].min()
        tag="BAD" if pdz<0.3*rdz else "ok"
        print("%s c%d-c%d n=%d rdz=%.4f pdz=%.4f matched=%d |gap| p10=%.4f med=%.4f flip=%.2f min3d=%.4f zrange_i=%.4f zrange_j=%.4f" % (
            tag,i,j,sel.sum(),rdz,pdz,len(g),np.percentile(abs(g),10) if len(g) else -1,np.median(abs(g)) if len(g) else -1,flip,mind,
            np.ptp(P[ci,2]),np.ptp(P[cj,2])))
        if tag=="BAD": allf.append(flip); mins.append(mind)
if allf: print("# BAD pairs: flip mean %.2f max %.2f; min3d min %.4f median %.4f" % (np.nanmean(allf),np.nanmax(allf),min(mins),np.median(mins)))

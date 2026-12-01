import sys, numpy as np
from pxr import Usd
st=Usd.Stage.Open(sys.argv[1])
for p in st.Traverse():
    if p.GetTypeName()!='TetMesh' or not p.GetAttribute('omniphysics:restShapePoints'): continue
    r=np.array(p.GetAttribute('omniphysics:restShapePoints').Get(),float); q=np.array(p.GetAttribute('points').Get(),float)
    rc=r-r.mean(0); qc=q-q.mean(0)
    U,S,Vt=np.linalg.svd(rc.T@qc); d=np.sign(np.linalg.det(U@Vt)); D=np.diag([1,1,d]); R=U@D@Vt
    s=(S*np.diag(D)).sum()/(rc**2).sum()
    res=np.linalg.norm(s*rc@R-qc,axis=1)
    # affine per-axis stretch in the rest frame
    A,*_=np.linalg.lstsq(rc,qc,rcond=None); sv=np.linalg.svd(A,compute_uv=False)
    ext=(r.max(0)-r.min(0)).max()
    print(f"{p.GetName():28s} n={len(r):5d} ext={ext:.3f} sim_s={s:.4f} resid_rms={np.sqrt((res**2).mean())*1e3:.2f}mm max={res.max()*1e3:.2f}mm affine_sv={np.round(sv,4)}")

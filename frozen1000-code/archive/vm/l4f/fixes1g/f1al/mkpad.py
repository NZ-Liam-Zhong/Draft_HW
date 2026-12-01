# fixer1al: pad thickness 14 -> T mm (piecewise-linear z remap above the 3 mm strap top); x,y, topology untouched.
import numpy as np,sys,json
T=float(sys.argv[1]); src=sys.argv[2]; out=sys.argv[3]
def remap(z):
    zt=3e-3; return np.where(z<=zt+1e-9,z,zt+(z-zt)*(T*1e-3-zt)/(14e-3-zt))
def vol(v,t):
    a,b,c,d=[v[t[:,j]] for j in range(4)]; return np.einsum('ij,ij->i',np.cross(b-a,c-a),d-a)/6
res={}
for i in (1,2):
    d=np.load(f'{src}/weight_{i}.npz'); v=d['vertices'].copy(); t=d['tets']
    v0=vol(v,t); v[:,2]=remap(v[:,2]); v1=vol(v,t)
    assert (v1>0).all()
    m0=v0.sum()*1600; rho=m0/v1.sum()
    np.savez(f'{out}/weight_{i}.npz',vertices=v,tets=t)
    res[i]=dict(mass_kg=round(m0,5),vol0=v0.sum(),vol1=v1.sum(),density=rho,zlevels=sorted(set(np.round(v[:,2]*1000,3))),
                minvolratio=float((v1/v0).min()),ext_mm=(1000*(v.max(0)-v.min(0))).round(2).tolist())
print(json.dumps(res,indent=1))

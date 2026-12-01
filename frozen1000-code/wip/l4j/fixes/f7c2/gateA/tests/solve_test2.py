import sys, time, numpy as np
sys.path.insert(0, sys.argv[1])
from robosimstudio.engines.superdex.bridge import SuperdexBridge as S
rng = np.random.default_rng(2)
def case(nr, ns):
    m = 0.002; A = np.zeros((6, 6)); A[:3, :3] = m*np.eye(3); A[3:, 3:] = np.diag(rng.uniform(1e-8, 1e-7, 3)); A += 4e-4*rng.uniform(0,50)*np.eye(6)
    b = rng.normal(0, 1e-3, 6)
    jac=[]; floor=[]; mus=[]
    for _ in range(nr):
        arm = rng.normal(0, .01, 3); n=np.array([0,0,1.0]); t1=np.array([1.0,0,0]); t2=np.array([0,1.0,0])
        for d in (n,t1,t2): jac.append(np.r_[d, np.cross(arm, d)])
        floor.append(rng.normal(0, .01)); mus.append(0.6)
    sj=[]; sf=[]
    for _ in range(ns):
        arm = rng.normal(0, .01, 3); n = np.array([0,0,-1.0])+rng.normal(0,.05,3); n/=np.linalg.norm(n)
        sj.append(np.r_[n, np.cross(arm, n)]); sf.append(rng.normal(0, .01))
    J=np.array(jac).reshape(-1,6); sj=np.array(sj); vs=rng.normal(0,.01,6)
    floor=(J[0::3]@vs - rng.uniform(0,.01,nr)) if nr else np.array(floor); sf=sj@vs-rng.uniform(0,.01,ns)
    return A,b,J,np.asarray(floor),np.array(mus),sj,sf
worst=0; tt={0:[],2:[]}
for trial in range(100):
    nr = 0 if trial < 50 else 2
    A,b,J,f,mu,sj,sf = case(nr, 60)
    t=time.time(); v1,p = S._solve_pressed(A,b,J,f,mu,sj,sf); tt[nr].append(time.time()-t)
    v0=np.linalg.solve(A,b)
    if nr==0:
        # ref: brute QP by scipy SLSQP
        from scipy.optimize import minimize
        r=minimize(lambda v: 0.5*(v-v0)@A@(v-v0)*1e6, v0, jac=lambda v: A@(v-v0)*1e6, constraints=[{"type":"ineq","fun":lambda v: sj@v-sf,"jac":lambda v: sj}], method="SLSQP", options={"ftol":1e-14,"maxiter":500})
        ob=lambda v:0.5*(v-v0)@A@(v-v0)
        worst=max(worst, (ob(v1)-ob(r.x))/max(ob(r.x),1e-30))
    viol=np.max(np.r_[sf-sj@v1,0]); print("soft viol", viol) if viol>1e-6 else None
    if nr and not np.all(J[0::3]@v1 >= f-1e-6): vr=S._solve_contacted(A,b,J,f,mu); print("rigid viol new", (J[0::3]@v1-f).round(5), "f7c alone", (J[0::3]@vr-f).round(5), "soft viol new", viol)
print("frictionless: worst rel objective excess vs SLSQP", worst)
print("ms nr=0", np.mean(tt[0])*1e3, "nr=2", np.mean(tt[2])*1e3)

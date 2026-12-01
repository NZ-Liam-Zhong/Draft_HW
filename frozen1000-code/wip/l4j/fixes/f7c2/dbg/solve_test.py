import sys, time, numpy as np
sys.path.insert(0, sys.argv[1])
from robosimstudio.engines.superdex.bridge import SuperdexBridge as S
rng = np.random.default_rng(1)
worst = 0
for trial in range(200):
    m = 0.002; I = np.diag(rng.uniform(1e-8, 1e-7, 3))
    A = np.zeros((6, 6)); A[:3, :3] = m*np.eye(3); A[3:, 3:] = I
    K = rng.uniform(0, 50); A += 4e-4*K*np.eye(6)
    b = rng.normal(0, 1e-3, 6)
    nr = rng.integers(0, 3); ns = rng.integers(1, 40)
    def frame(n):
        n = n/np.linalg.norm(n); t1 = np.cross(n, [1,0,0] if abs(n[0])<.9 else [0,1,0]); t1/=np.linalg.norm(t1); return n, t1, np.cross(n, t1)
    jac=[]; floor=[]; mus=[]
    for _ in range(nr):
        arm = rng.normal(0, .01, 3)
        for d in frame(np.array([0,0,1.0])+rng.normal(0,.1,3)): jac.append(np.r_[d, np.cross(arm, d)])
        floor.append(rng.normal(0, .01)); mus.append(0.6)
    sj=[]; sf=[]
    for _ in range(ns):
        arm = rng.normal(0, .01, 3); n = np.array([0,0,-1.0])+rng.normal(0,.05,3); n/=np.linalg.norm(n)
        sj.append(np.r_[n, np.cross(arm, n)]); sf.append(rng.normal(0, .01))
    jac=np.array(jac).reshape(-1,6); sj=np.array(sj)
    v1, push = S._solve_pressed(A, b, jac, np.array(floor), np.array(mus), sj, np.array(sf))
    # reference: triples with mu 0
    J2=list(jac); fl=list(floor); mu=list(mus)
    for r, f in zip(sj, sf):
        n=r[:3]; arm=None
        J2 += [r, np.zeros(6), np.zeros(6)]; fl.append(f); mu.append(0.0)
    J2=np.array(J2)
    # zero tangent rows have zero diag; reference solver guards with 1e-30 -> lam 0 ok
    with np.errstate(all="ignore"):
        vr = S._solve_contacted(A, b, J2, np.array(fl), np.array(mu))
    viol = np.max(np.r_[np.array(sf) - sj@v1, 0.0])
    worst = max(worst, np.max(np.abs(v1-vr))/max(np.max(np.abs(vr)),1e-9))
    vref = np.max(np.r_[np.array(sf) - sj@vr, 0.0])
    if viol > 1e-6: print("trial", trial, "viol new", viol, "ref", vref, "nr", nr, "rel diff", np.max(np.abs(v1-vr))/max(np.max(np.abs(vr)),1e-9))
print("max rel diff vs reference", worst)
t=time.time()
for _ in range(20): S._solve_pressed(A, b, jac, np.array(floor), np.array(mus), np.tile(sj,(8,1)), np.tile(np.array(sf),8))
print("ms per solve (", 8*len(sj), "soft rows )", (time.time()-t)/20*1e3)

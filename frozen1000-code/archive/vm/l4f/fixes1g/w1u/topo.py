import numpy as np, json
z = np.load("probe.npz"); W, Rw, tri = z["W"], z["Rw"], z["tri"].reshape(-1,3)
print("rest bbox", Rw.min(0).round(4), Rw.max(0).round(4))
print("cur bbox", W.min(0).round(4), W.max(0).round(4))
zs = np.unique(Rw[:,2].round(4)); print("rest z levels", zs[:20], len(zs))
xs = np.unique(Rw[:,0].round(4)); ys = np.unique(Rw[:,1].round(4)); print("nx", len(xs), xs[:3], xs[-3:], "ny", len(ys), ys[:3], ys[-3:])
for lo,hi,name in ((0,576,"A"),(576,1108,"B")):
    R = Rw[lo:hi]; print(name, R.min(0).round(4), R.max(0).round(4), np.unique(R[:,2].round(4)))
# per vertex: degree, and which other-layer neighbours
E = np.unique(np.sort(np.r_[tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]],1),axis=0)
lr = np.linalg.norm(Rw[E[:,0]]-Rw[E[:,1]],axis=1); print("rest edge len min/max", lr.min().round(5), lr.max().round(5), "nE", len(E))
cross = E[(E[:,0]<576)&(E[:,1]>=576)]; print("cross-layer edges", len(cross), cross[:5])
# rows/cols of top layer
print("idx 0..20 rest", Rw[:20].round(3).tolist())
print("idx 576..600", Rw[576:600].round(3).tolist())
print("idx 1088..1108", Rw[1088:1108].round(3).tolist())
d = json.load(open("probe.json"))["strips"]
for k in sorted(d):
    if "attachment" in k: print(k, d[k]["idx"], np.array(Rw[d[k]["idx"]]).round(3).tolist()[:2])
    else: m=np.array(d[k]["m"]); print(k, m[3,:3].round(4), "z-axis", m[2,:3].round(3), "half", np.round(d[k]["half"],4))

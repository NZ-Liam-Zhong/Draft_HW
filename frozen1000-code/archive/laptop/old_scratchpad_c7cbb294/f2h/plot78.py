import json, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
d=json.load(open("cont78.json")); fig,axs=plt.subplots(7,3,figsize=(9,21))
for r,(k,v) in enumerate(sorted(d.items())):
    P=np.array(v["P"]); c=v["c"]; idx=v["idx"]
    for j,(a,b) in enumerate([(0,1),(0,2),(1,2)]):
        ax=axs[r,j]; k0=0
        for n in c:
            f=idx[k0:k0+n]+[idx[k0]]; k0+=n; ax.plot(P[f,a],P[f,b],lw=0.3,c='k')
        ax.set_aspect('equal'); ax.set_title(f"asset {k} {'xyz'[a]}{'xyz'[b]}",fontsize=8)
plt.tight_layout(); plt.savefig("cont78.png",dpi=60)

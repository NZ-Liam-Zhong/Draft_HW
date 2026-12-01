import json,numpy as np,sys
L=json.load(open("recovered_layout.json"))
def obj(p):
    V=[]
    for l in open(p):
        if l.startswith("v "): V.append([float(x) for x in l.split()[1:4]])
    return np.array(V)
print({k:v.get("origin") for k,v in L.items() if k.startswith("ring_") and k!="ring_tray"})
Tw=obj("ring_tray.obj")+np.array(L["ring_tray"]["origin"])
Cw=obj("tray_context_rings.obj")+np.array(L["tray_context_rings"]["origin"])
for k in range(1,8):
    W=obj(f"ring_{k}.obj")+np.array(L[f"ring_{k}"]["origin"])+[0,0,.0004]
    lo,hi=W.min(0),W.max(0); c=(lo+hi)/2
    def under(P):
        m=(abs(P[:,0]-c[0])<(hi[0]-lo[0])/2)&(abs(P[:,1]-c[1])<(hi[1]-lo[1])/2); return P[m,2]
    u=under(Tw); uc=under(Cw)
    f=lambda a: np.round(np.percentile(a,[0,50,100]),4).tolist() if len(a) else "-"
    print(k,"ring z %.4f..%.4f size %.1fx%.1fx%.1f mm"%(lo[2],hi[2],*(1000*(hi-lo))),"tray n%d %s"%(len(u),f(u)),"ctx n%d %s"%(len(uc),f(uc)))

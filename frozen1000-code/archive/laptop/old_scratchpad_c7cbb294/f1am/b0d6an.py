import json,numpy as np,sys
d=json.load(open(sys.argv[1]))
B=np.array(d["bag_1"]); c=B.mean(0); u,s,vt=np.linalg.svd(B-c); n=vt[2]  # thin axis of bag_1
print("bag_1 n",B.shape,"centre",c.round(4),"thin axis",n.round(3),"thickness along n",np.ptp((B-c)@n).round(4),"extents",[np.ptp((B-c)@vt[i]).round(3) for i in range(3)])
for i in range(1,5):
    k=f"band_{i:02d}"; v=d[k]
    if isinstance(v,str): print(k,v); continue
    P=np.array(v); r=(P-c)
    a=r@vt[0]; b=r@vt[1]; h=r@n
    # film points near each band point laterally
    fa=(B-c)@vt[0]; fb=(B-c)@vt[1]; fh=(B-c)@n
    inside=0
    for j in range(len(P)):
        m=(abs(fa-a[j])<0.012)&(abs(fb-b[j])<0.012)
        if m.any() and (fh[m]>h[j]).any() and (fh[m]<h[j]).any(): inside+=1
    print(k,P.shape,"centre",P.mean(0).round(4),"a",a.min().round(3),a.max().round(3),"b",b.min().round(3),b.max().round(3),"h",h.min().round(4),h.max().round(4),"film both sides",inside,"/",len(P))
print("film h range",((B-c)@n).min().round(4),((B-c)@n).max().round(4))

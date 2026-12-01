import re,sys,numpy as np
txt=open(sys.argv[1]).read(); name=sys.argv[2]; tip=np.array(eval(sys.argv[3]))
i=txt.index(f"def Mesh \"{name}\""); KEY=sys.argv[4] if len(sys.argv)>4 else "restShapePoints = ["; j=txt.index(KEY,i); k=txt.index("]",j+len(KEY))
S=np.array([float(x) for x in re.findall(r"[-0-9.e]+",txt[j+len(KEY):k])]).reshape(-1,3)
c=S.mean(0); _,_,Vt=np.linalg.svd(S-c); n=Vt[2]
v=S[tip[-1]]-S[tip[0]]; v-=n*(v@n); v/=np.linalg.norm(v); u=np.cross(n,v)
if (S[tip].mean(0)-c)@u<0: u=-u
U,V,H=(S-c)@u,(S-c)@v,(S-c)@n; hm=np.median(H); lay=H>hm
print(name,"npts",len(S),"ptpH",np.ptp(H).round(4),"U range",U.min().round(4),U.max().round(4))
print("tip U",U[tip].round(4),"tip layer",lay[tip],"H",H[tip].round(4))
for L in (True,False): print("layer",L,"n",lay.sum() if L else (~lay).sum(),"Umax",U[lay==L].max().round(4))
print("Hist H", np.histogram(H,8)[0], np.histogram(H,8)[1].round(4))

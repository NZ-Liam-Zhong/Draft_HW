import json,numpy as np
from pxr import Usd
D="/home/test/rss/fixes1c/egoinfinity__7ea35b0d99a940c7837851d9715e0339"
st=Usd.Stage.Open(D+"/film/isaac/scene.usda")
ti=json.load(open(D+"/twin/twin_info.json"))["bodies"]
z=np.load(D+"/twin/assets/case_tets.npz"); print({k:z[k].shape for k in z.files})
v=z[[k for k in z.files if z[k].ndim==2 and z[k].shape[1]==3 and z[k].dtype.kind=='f'][0]]
print("asset local z", v[:,2].min().round(4), v[:,2].max().round(4), "xy", v[:,0].min().round(4),v[:,0].max().round(4),v[:,1].min().round(4),v[:,1].max().round(4))
# floor top: max z of nodes with |x|<.03,|y|<.07 and z<.005
m=(abs(v[:,0])<.03)&(abs(v[:,1])<.07)&(v[:,2]<.005); print("floor top local", v[m,2].max().round(4) if m.any() else None)
for i in range(1,9):
    c=f"case_{i:02d}"; p=np.array(st.GetPrimAtPath(f"/root/Deformables/{c}").GetAttribute("points").Get(),float)
    sz=ti[c]["pose"][2]; print(c,"spec z",sz,"pts z",p[:,2].min().round(4),p[:,2].max().round(4),"bias mm",round((sz-p[:,2].min())*1e3+v[:,2].min()*1e3,2),"height mm",round((p[:,2].max()-p[:,2].min())*1e3,2), "mean-z vs spec mm", round((p[:,2].mean()-sz)*1e3,2))
print("asset mean z mm", round(v[:,2].mean()*1e3,2))

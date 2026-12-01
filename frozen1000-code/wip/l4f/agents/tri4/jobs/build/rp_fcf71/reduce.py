# reduce.py <src_usda> <dst_usda> <mode R|R2>: deactivate prims for the one-bag/one-case repro (pxr only, no simulation)
import sys
from pxr import Usd
src,dst,mode=sys.argv[1:4]; st=Usd.Stage.Open(src)
off=['/root/Deformables/'+n for n in ('plastic_bag_1','plastic_bag_2','stock_bag_0','stock_bag_1','stock_bag_2','finished_bag_0','finished_bag_1','finished_bag_2')]
off+=['/root/Mechanisms/bag_seal_1','/root/Mechanisms/bag_seal_2']
if mode=='R':
    for p in st.GetPrimAtPath('/root/Robots').GetChildren():
        if p.GetName()!='articulation': off.append(str(p.GetPath()))
    for p in st.GetPrimAtPath('/root/Objects').GetChildren():
        if p.GetName()!='ring_0': off.append(str(p.GetPath()))
    off+=['/root/Mechanisms/box_clasp_1','/root/Mechanisms/box_clasp_2']
n=0
for p in off:
    q=st.GetPrimAtPath(p)
    if q and q.IsValid(): q.SetActive(False); n+=1
    else: print('missing',p)
st.GetRootLayer().Export(dst); print('deactivated',n,'->',dst)

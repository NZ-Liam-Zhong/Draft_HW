import sys
from pxr import Usd
def dump(path):
    s=Usd.Stage.Open(path); r={}
    for p in Usd.PrimRange(s.GetPrimAtPath('/root/Rods/spring_cord')):
        n=str(p.GetPath()).split('/spring_cord/')[-1]
        if '/element_' in n: continue
        d={a.GetName():a.Get() for a in p.GetAuthoredAttributes() if not a.GetName().startswith(('xformOp','primvars'))}
        r[n]=d
    return r
a=dump(sys.argv[1]); b=dump(sys.argv[2])
for k in sorted(set(a)|set(b)):
    if not any(x in k for x in ('seg_000','seg_011','joint_000','joint_011')) and k not in ('spring_cord',): continue
    da=a.get(k,{}); db=b.get(k,{})
    for n in sorted(set(da)|set(db)):
        va,vb=da.get(n),db.get(n)
        if str(va)!=str(vb) or 'mass' in n or 'radius' in n or 'stiff' in n: print(k,n,'| ship',str(va)[:70],'| graft',str(vb)[:70])
tm=lambda r: sum(v.get('physics:mass',0) for v in r.values())
print('total mass ship',tm(a),'graft',tm(b))

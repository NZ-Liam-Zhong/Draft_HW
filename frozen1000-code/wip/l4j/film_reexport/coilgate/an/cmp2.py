import sys
exec(open('cmp.py').read().split('a=dump')[0])
a=dump(sys.argv[1]); b=dump(sys.argv[2])
for k in sorted(set(a)|set(b)):
    da=a.get(k,{}); db=b.get(k,{})
    diff=[n for n in set(da)|set(db) if str(da.get(n))!=str(db.get(n))]
    if not diff: continue
    out=[]
    if 'physics:mass' in diff: out.append('mass %.3g->%.3g'%(da['physics:mass'],db['physics:mass']))
    if 'radius' in diff: out.append('rad %.4g->%.4g'%(da['radius'],db['radius']))
    if 'height' in diff: out.append('h %.4g->%.4g'%(da['height'],db['height']))
    s='drive:rotX:physics:stiffness'
    if s in diff: out.append('kb %.3g->%.3g (x%.2f)'%(da[s],db[s],db[s]/da[s]))
    s='drive:transZ:physics:stiffness'
    if s in diff: out.append('kz None->%.3g'%db[s])
    rest=[n for n in diff if not any(x in n for x in ('mass','radius','height','Inertia','rot','transZ'))]
    print(k,'; '.join(out),rest[:4])

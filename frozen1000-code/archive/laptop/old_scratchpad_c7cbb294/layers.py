import re,sys,numpy as np
f=sys.argv[1]; pat=sys.argv[2]
name=None; L={}; extra={}
for l in open(f):
    m=re.search(r'def (\w+) "(\w+)"',l)
    if m: name=m.group(2)
    s=l.strip()
    if name and name.startswith(pat) and s.startswith(('point3f[] points =','custom point3f[] omniphysics:restShapePoints','custom float physxCollision:restOffset','custom float physxCollision:contactOffset')):
        if 'points =' in s and not 'restShape' in s:
            L[name]=np.array([tuple(map(float,t.split(','))) for t in re.findall(r'\(([^()]*)\)',s)])
        elif 'Offset' in s: extra.setdefault(name,[]).append(s.split()[-3].split(':')[-1]+'='+s.split()[-1])
prev=None
for n in sorted(L):
    P=L[n]; z=P[:,2]
    print(f'{n:28s} n={len(P)} zmin={z.min():.4f} zmax={z.max():.4f} span={1000*(z.max()-z.min()):.2f}mm', ('gap_to_prev=%.2fmm'%(1000*(z.min()-prev)) if prev is not None else ''), extra.get(n,''))
    prev=z.max()

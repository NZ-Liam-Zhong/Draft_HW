import re,sys
f=sys.argv[1]; pat=sys.argv[2] if len(sys.argv)>2 else ''
name=None
for l in open(f):
    m=re.search(r'def (\w+) "(\w+)"',l)
    if m: name=m.group(2)
    s=l.strip()
    if s.startswith('point3f[] points =') and name and pat in name:
        pts=[tuple(map(float,t.split(','))) for t in re.findall(r'\(([^()]*)\)',s)]
        zs=[p[2] for p in pts]
        lo=min(pts,key=lambda p:p[2])
        print(f'{name:32s} n={len(pts):4d} zmin={min(zs):.4f} zmax={max(zs):.4f} lowpt=({lo[0]:.3f},{lo[1]:.3f})')

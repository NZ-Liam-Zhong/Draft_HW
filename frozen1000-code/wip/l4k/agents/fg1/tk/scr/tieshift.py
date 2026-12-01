# search per-pouch xy shift of the tie cluster minimising the worst link lateral gap to film above/below (pocket r=12mm)
import sys,math; sys.path.insert(0,'/home/test/rss/agents/fg1/tk'); import npy
links,pts=sys.argv[1:3]; R=int(sys.argv[3]) if len(sys.argv)>3 else 12
P=npy.load(pts); L=[]
for ln in open(links):
  f=ln.split()
  if len(f)<4 or not f[0].startswith('tie_'): continue
  for s in f[3:]:
    x,y,z=map(float,s.rstrip('X').split(',')); L.append((f[0],x,y,z))
def worst(dx,dy):
  w=0;wt=None
  for t,x,y,z in L:
    x+=dx;y+=dy
    a=min([math.hypot(p[0]-x,p[1]-y) for p in P if p[2]>z]+[1]); b=min([math.hypot(p[0]-x,p[1]-y) for p in P if p[2]<z]+[1])
    m=max(a,b)
    if m>w: w=m;wt=t
  return w,wt
res=[]
for i in range(-R,R+1,2):
  for j in range(-R,R+1,2):
    w,t=worst(i/1000,j/1000); res.append((w,i,j,t))
res.sort(); w0=worst(0,0)
print('now %.1f mm %s'%(w0[0]*1000,w0[1]))
for w,i,j,t in res[:5]: print('dx %d dy %d worst %.1f mm %s'%(i,j,w*1000,t))

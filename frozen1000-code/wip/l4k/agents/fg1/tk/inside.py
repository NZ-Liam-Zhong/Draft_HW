import sys,json
sys.path.insert(0,'/home/test/rss/agents/fg1/tk'); import npy
d=sys.argv[1]; g=json.load(open(d+'/goal_GATE_FAILED.json'))
for i in (1,2,3):
  P=npy.load(d+'/bag_%d_points.npy'%i); c=g['poses']['case_%d'%i]
  L=[(p[0]-c[0],p[1]-c[1],p[2]-c[2]) for p in P]
  ins=[(round(x*1000,1),round(y*1000,1),round(z*1000,1)) for x,y,z in L if abs(x)<0.023 and abs(y)<0.0215 and -0.00725<z<0.00725]
  near=[l for l in L if abs(l[0])<0.03 and abs(l[1])<0.03]
  zs=sorted(round(l[2]*1000,1) for l in near)
  print('bag',i,'n',len(P),'inside-hull',len(ins),ins[:12]); print('  z of pts over footprint',zs[:8],'...',zs[-8:])

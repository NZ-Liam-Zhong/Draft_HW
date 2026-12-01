import sys,json; sys.path.insert(0,'/home/test/rss/agents/fg1/tk'); import npy
d=sys.argv[1]; g=json.load(open(d+'/'+sys.argv[2]))
for b,v in g['deformable_points'].items():
  P=npy.load(d+'/'+v['file']); z=sorted(p[2] for p in P); n=len(z)
  print(b,'z min %.4f p10 %.4f p50 %.4f max %.4f'%(z[0],z[n//10],z[n//2],z[-1]))
for k,p in g['poses'].items(): print(k,[round(x,4) for x in p[:3]])

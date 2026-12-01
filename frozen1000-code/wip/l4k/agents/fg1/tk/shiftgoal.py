# shiftgoal.py src_dir dst_dir dz [items comma list or ALL]  : shift goal poses (listed items) and every deformable_points npy by dz (world z)
import sys,json,os,shutil; sys.path.insert(0,'/home/test/rss/agents/fg1/tk'); import npy
s,d,dz=sys.argv[1],sys.argv[2],float(sys.argv[3]); its=sys.argv[4] if len(sys.argv)>4 else 'ALL'
os.makedirs(d,exist_ok=True); g=json.load(open(s+'/goal.json'))
for k,p in g['poses'].items():
  if its=='ALL' or k in its.split(','): p[2]=round(p[2]+dz,6)
for b,v in g['deformable_points'].items():
  P=npy.load(s+'/'+v['file']); npy.save(d+'/'+v['file'],[(x,y,z+dz) for x,y,z in P])
  v['source']=(v.get('source','')+' | fg1: shifted %+.4f m in z onto the support the bag rests on with the realistic film'%dz)
json.dump(g,open(d+'/goal.json','w'),indent=1); print('ok',d)

# shiftxy.py src_dir dst_dir dx dy [items comma list or ALL] : shift goal poses (items) + every deformable_points npy by (dx,dy) world
import sys,json,os; sys.path.insert(0,'/home/test/rss/agents/fg1/tk'); import npy
s,d,dx,dy=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]); its=sys.argv[5] if len(sys.argv)>5 else 'ALL'
os.makedirs(d,exist_ok=True); g=json.load(open(s+'/goal.json'))
mov=[k for k in g['poses'] if its=='ALL' or k in its.split(',')]
for k in mov: p=g['poses'][k]; p[0]=round(p[0]+dx,6); p[1]=round(p[1]+dy,6)
for b,v in g['deformable_points'].items():
  P=npy.load(s+'/'+v['file']); npy.save(d+'/'+v['file'],[(x+dx,y+dy,z) for x,y,z in P])
  v['source']=(v.get('source','')+' | fg1: shifted (%+.4f,%+.4f) m in xy to centre the stack on the settled existing parcel top'%(dx,dy))
json.dump(g,open(d+'/goal.json','w'),indent=1); print('ok',d,len(mov),'poses')

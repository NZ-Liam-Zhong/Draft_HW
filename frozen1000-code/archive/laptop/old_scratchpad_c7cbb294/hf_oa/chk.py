import numpy as np, sys
from shapely.geometry import MultiPoint, Point
a=dict(np.load(sys.argv[1]))
packs=sorted({k.split('_bag__points')[0] for k in a if k.startswith('stock_') and k.endswith('_bag__points')})
H={p:MultiPoint([tuple(x) for x in a[p+'_bag__points'][:,:2]]).convex_hull for p in packs}
L=a['label_strip__points']; worst=0
for pt in L:
    for p in packs:
        if H[p].contains(Point(pt[0],pt[1])):
            top=a[p+'_bag__points'][:,2].max(); worst=max(worst, top+.0015-pt[2])
print('label_strip deficit mm', round(worst*1000,1))
allb=np.concatenate([a[p+'_bag__points'] for p in packs]); print('max x', allb[:,0].max().round(4),'y range',allb[:,1].min().round(3),allb[:,1].max().round(3))
for o in ('backing_paper_0','backing_paper_1','backing_paper_2','pe_bag','white_pad','label'):
    P=a[o+'__points'];hp=MultiPoint([tuple(x) for x in P[:,:2]]).convex_hull
    for p in packs:
        if hp.intersects(H[p]): print(o,'under/over',p, 'obj z',P[:,2].min().round(4),P[:,2].max().round(4),'bag z',a[p+'_bag__points'][:,2].min().round(4))

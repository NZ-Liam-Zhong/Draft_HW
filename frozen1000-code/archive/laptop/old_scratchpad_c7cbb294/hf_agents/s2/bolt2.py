"""Silver bolt: 6 mm shank x 20 mm, hex head 9 mm across flats x 3.5 mm (flats facing +-z), axis along +x."""
import math,sys,os,numpy as np,trimesh
out=sys.argv[1]
def prism(x0,x1,n,r):
    ring=[(r*math.cos(2*math.pi*k/n), r*math.sin(2*math.pi*k/n)) for k in range(n)]
    return trimesh.convex.convex_hull(np.array([(x,y,z) for x in (x0,x1) for y,z in ring]))
shank=prism(-0.0115,0.0085,12,0.003)
head=prism(0.0085,0.012,6,0.0045/math.cos(math.pi/6))
for m in (shank,head): assert m.is_volume
shank.export(os.path.join(out,'silver_bolt_c00.obj')); head.export(os.path.join(out,'silver_bolt_c01.obj'))
trimesh.util.concatenate([shank,head]).export(os.path.join(out,'silver_bolt.obj'))
print(shank.bounds.round(4).tolist(),head.bounds.round(4).tolist(),'vol mm3',round((shank.volume+head.volume)*1e9))

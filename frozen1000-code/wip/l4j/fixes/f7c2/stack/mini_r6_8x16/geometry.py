"""Local, physically disconnected cardstock leaves; no rigid stack surrogate."""
from pathlib import Path
import math
import numpy as np

def cards_mesh(name, count=16, angle=68, pitch=0.0017, ni=3, nj=6):
    vertices, faces = [], []
    a=math.radians(angle)
    for k in range(count):
        base=len(vertices)
        for j in range(nj+1):
            for i in range(ni+1):
                u=i*.05/ni
                vertices.append(((k*pitch if angle else 0)+u*math.cos(a), j*.10/nj, u*math.sin(a)+(k*pitch if not angle else 0)))
        for j in range(nj):
            for i in range(ni):
                v=base+j*(ni+1)+i
                faces.extend([(v,v+1,v+ni+2),(v,v+ni+2,v+ni+1)])
    p=Path('assets')/(name+'.obj')
    with p.open('w') as f:
        for v in vertices: f.write('v '+' '.join(map(str,v))+'\n')
        for t in faces: f.write('f '+' '.join(str(i+1) for i in t)+'\n')
    return str(p.resolve()), np.array(vertices)

def rectangle_loop(x0,x1,y,z0,z1,n=12):
    # Equal arc-length nodes on a rounded rectangle avoid tiny rod elements.
    r=.0015
    corners=[(x1-r,z1-r,0),(x0+r,z1-r,90),(x0+r,z0+r,180),(x1-r,z0+r,270)]
    outline=[]
    for cx,cz,start in corners:
        for t in np.linspace(start,start+90,12):
            a=math.radians(t);outline.append((cx+r*math.cos(a),cz+r*math.sin(a)))
    p=np.array(outline+[outline[0]])
    lens=np.linalg.norm(np.diff(p,axis=0),axis=1)
    cum=np.r_[0,np.cumsum(lens)]
    result=[]
    for d in np.linspace(0,cum[-1],4*n,endpoint=False):
        k=min(np.searchsorted(cum,d,side='right')-1,len(lens)-1)
        v=p[k]+(p[k+1]-p[k])*(d-cum[k])/lens[k]
        result.append((float(v[0]),y,float(v[1])))
    return tuple(result)

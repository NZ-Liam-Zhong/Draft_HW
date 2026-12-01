import math,numpy as np,sys
def poly(x,y,ang,size):
    a=math.radians(ang);c,s=math.cos(a),math.sin(a);w,h=size[0]/2,size[1]/2
    return [(x+c*u-s*v,y+s*u+c*v) for u,v in [(-w,-h),(w,-h),(w,h),(-w,h)]]
def clip(subject,clipper):
    def inside(p,a,b): return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])>=0
    def inter(p,q,a,b):
        x1,y1=p;x2,y2=q;x3,y3=a;x4,y4=b;d=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
        t=((x1-x3)*(y3-y4)-(y1-y3)*(x3-x4))/d; return (x1+t*(x2-x1),y1+t*(y2-y1))
    out=subject
    for i in range(len(clipper)):
        a,b=clipper[i],clipper[(i+1)%len(clipper)];inp=out;out=[]
        if not inp: break
        s=inp[-1]
        for e in inp:
            if inside(e,a,b):
                if not inside(s,a,b): out.append(inter(s,e,a,b))
                out.append(e)
            elif inside(s,a,b): out.append(inter(s,e,a,b))
            s=e
    return out
def area(P): return abs(sum(P[i][0]*P[(i+1)%len(P)][1]-P[(i+1)%len(P)][0]*P[i][1] for i in range(len(P))))/2 if len(P)>2 else 0
def layout(skip_fn=None):
    rng=np.random.default_rng(310); loose=[]
    for layer in range(4):
        for j in range(6):
            for i in range(7):
                x=-0.18+i*0.092+rng.uniform(-0.027,0.027); y=-0.29+j*0.105+rng.uniform(-0.035,0.035)
                if x>0.445 or (i==0 and j in (0,2,3,4,5)): continue
                kind='black' if rng.random()<(.45-.055*i) else 'care'
                ang=rng.uniform(-85,85)
                size=(.065,.145) if kind=='black' else (.045,.10)
                loose.append((f'loose_tag_{layer}_{j}_{i}',x,y,ang,size,0.751+layer*0.006+(i%3)*0.001+(j%2)*0.003))
    return loose
specs=[('white_stack_back',-.33483,.14555,6.5366,(.09285,.14541)),('white_stack_left',-.42945,-.04654,4.0813,(.09875,.14544)),
 ('black_stack_front',-.34032,-.19098,17.981,(.05436,.13888)),('gray_stack_middle',-.28014,-.09815,19.442,(.06284,.14799)),('black_stack_back',-.24185,-.0114,21.0366,(.06273,.1419))]
if __name__=='__main__':
    L=layout()
    for n,x,y,a,sz in specs:
        P=poly(x,y,a,sz)
        for ln,lx,ly,la,lsz,lz in L:
            I=clip(poly(lx,ly,la,lsz),P)
            if area(I)>0: print(n,'<-',ln,'overlap %.1f cm2 z %.3f'%(area(I)*1e4,lz))

import re,sys,numpy as np
f=sys.argv[1]; name=None; T={}; Q={}; pts={}
for l in open(f):
    m=re.search(r'def (\w+) "(\w+)"',l)
    if m: name=m.group(2)
    s=l.strip()
    if not name: continue
    if name.endswith('_keyholder'):
        if 'xformOp:translate' in s and name not in T: T[name]=np.array(eval(s.split('=')[1]))
        if 'xformOp:orient' in s and name not in Q: Q[name]=eval(s.split('=')[1])
    if name.endswith('_bag') and s.startswith('point3f[] points ='): pts[name]=np.array([tuple(map(float,t.split(','))) for t in re.findall(r'\(([^()]*)\)',s)])
def rot(q):
    w,x,y,z=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])
H=np.array([.0416,.02405,.0078])
for k in sorted(T):
    b=k.replace('_keyholder','_bag')
    if b not in pts: continue
    R=rot(Q[k]); L=(pts[b]-T[k])@R
    d=H-np.abs(L)            # >0 inside on that axis
    inside=(d>0).all(1)
    # distance outside box (0 if inside)
    out=np.linalg.norm(np.maximum(-d,0),axis=1)
    print(k,'center z %.4f'%T[k][2],'box up-axis world z comp %s'%np.round(R[2],2),'bag pts inside box',int(inside.sum()),'min clearance %.2f mm'%(out[~inside].min()*1000), 'n<1mm',int(((out<.001)&~inside).sum()))

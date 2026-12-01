import math, numpy as np
boxes=[((-0.0725,0.0725),(-0.033,0.033),0.0020),((-0.071,0.071),(0.036,0.038),0.0075),((-0.061,0.071),(0.015,0.035),0.0060),
((-0.0745,-0.0515),(-0.030,0.030),0.0060),((-0.0557,-0.0523),(0.0313,0.0347),0.0069)]
hx,hy,cz=-0.054,0.033,0.0077; r=0.00115; rc=r*math.sqrt(2)
sink=0.0004; m=0.0005
u=np.linspace(-0.011-m,0.011+m,23); v=np.linspace(-0.012-m,0.012+m,25)
U,V=np.meshgrid(u,v); pts=np.stack([U.ravel(),V.ravel()],1)
def ok(tdeg,az):
    t=math.radians(tdeg); d=np.array([math.cos(az),math.sin(az)])
    rise=rc*math.sin(t)
    for k in range(12):
        th=k*math.pi/6; R=np.array([[math.cos(th),-math.sin(th)],[math.sin(th),math.cos(th)]])
        P=pts@R.T  # in-plane coords ~ horizontal (small tilt)
        X=hx+P[:,0]; Y=hy+P[:,1]
        z=cz+rise-sink - math.tan(t)*(P@d)   # plane descends toward d
        for (x0,x1),(y0,y1),top in boxes:
            inside=(X>=x0)&(X<=x1)&(Y>=y0)&(Y<=y1)
            if np.any(inside & (z<top)): return False
    return True
for tdeg in (0,2,3,4,5,6,8,10):
    good=[k for k in range(16) if ok(tdeg,k*math.pi/8)] if tdeg else ([0] if ok(0,0) else [])
    print(tdeg, good)
print('fine')
for tdeg in (2.5,3,3.5,4,4.5):
    good=[a for a in range(0,360,3) if ok(tdeg,math.radians(a))]
    print(tdeg, good)

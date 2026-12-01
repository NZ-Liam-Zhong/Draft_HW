"""f7e band pre-strain test (equivalent of fixer 1s's staged rigid-card 8b05e381 twin): one 68-degree leaning stack of
16 rigid cards bound by the same pre-strained closed elastic loop as 8b05e381 (rest_scale .82). Old exporter (band axial
lock, no tension) lets the end card slide; with the pre-strain drive the band clamps the stack."""
from dataclasses import replace
import math
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from geometry import rectangle_loop
from elastic import ElasticLoopSpec

engine=rss.backend('superdex',substeps=2,feedback='off',linear_solver='ldlt',newton_iterations=4)
physics=rss.MUJOCO_500HZ.with_backend('paper',engine).with_backend('rod',engine).with_backend('cloth',engine)
scene=rss.Scene(cell='void',name='band_prestrain_test',physics=physics,render=replace(LAB,scenery=''))
# The bundle rests on a 40-degree incline (rubber mat): downhill is -y, along the band's axis, so only the band's
# clamping friction keeps the cards in the loop (tan 40 = 0.84 > card-band friction).
TILT=math.radians(40); P=np.array((0.,0.,.75))
R=np.array(((1,0,0),(0,math.cos(TILT),-math.sin(TILT)),(0,math.sin(TILT),math.cos(TILT))))
qt=np.array((math.sin(TILT/2),0,0,math.cos(TILT/2)))
def tp(p): return tuple(float(c) for c in R@(np.array(p)-P)+P)
def qmul(a,b):
    ax,ay,az,aw=a; bx,by,bz,bw=b
    return (aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz)
scene.add(rss.slab(name='incline',half=(.2,.2,.018),at=(*tp((0,0,.732)),*qt),color=(1,1,1),friction=1.2))
scene.add(rss.slab(name='floor',half=(1,1,.02),at=(0,0,.3),color=(.7,.7,.7)))
scene.add(rss.CameraSpec(name='side',width=640,height=360,fov_y=48,eye=(.25,-.25,.85),look_at=(0,0,.77)))
count,angle,pitch=16,68,.0017
a=math.radians(angle); x,y,z=0.,0.,.7524
w=(count-1)*pitch+.05*math.cos(a); h=.05*math.sin(a)
q=(0,math.sin(-a/2),0,math.cos(-a/2))
for k in range(count):
    c=(x-w/2+k*pitch+.025*math.cos(a), y, z+.025*math.sin(a))
    scene.add(rss.box(name=f'card_{k:02d}',half=(.025,.05,.0005),at=(*tp(c),*qmul(qt,q)),mass=.00325,friction=.45,color=(.9,.9,.9)))
loop=[tp(p) for p in rectangle_loop(x-w/2-.0018,x+w/2+.0018,y,.75105,z+h+.0018)]
scene.add(ElasticLoopSpec(name='bundle_band',nodes=loop,closed=True,rest_scale=.82,radius=.001,young_modulus=3e6,density=1100,mu_cable=.81,friction_falloff=.001,color=(.51,.38,.16),skin_samples='P1Q6',contact_gap=.0005))

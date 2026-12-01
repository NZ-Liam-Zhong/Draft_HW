import math
box="product_box_05"
def rel():
    tp,tq=g.tcp(); b,bq=world.pose(box)
    inv=(-tq[0],-tq[1],-tq[2],tq[3])
    from gripper import _rot,_qmul
    r=_rot(inv,tuple(x-y for x,y in zip(b,tp))); rq=_qmul(inv,bq)
    return [round(v,4) for v in r],[round(v,3) for v in rq]
p,q=world.pose(box); yaw=quat_yaw_deg(q); lo,hi=world.bbox(box)
g.open(); g.move_to((p[0],p[1],hi[2]+0.12),yaw_quat(yaw),speed=0.5)
g.move_to((p[0],p[1],p[2]+0.004),speed=0.1); g.close()
log("grasped rel", rel())
def track(target, quat, speed, tag):
    g.move_to(target, quat, speed=speed, wait=False)
    while g.busy:
        world.step(50)
        log(tag, round(world.t,2), "rel", rel())
track((p[0],p[1],0.80),None,0.2,"up"); g.wait(1.0); log("hover1s",rel())
track((p[0],p[1],0.80),yaw_quat(0),None,"rot")
track((0.03,-0.73,0.80),None,0.15,"transit")

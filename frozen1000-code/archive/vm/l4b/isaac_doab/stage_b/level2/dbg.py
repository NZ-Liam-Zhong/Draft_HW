box="product_box_05"
p,q=world.pose(box); yaw=quat_yaw_deg(q); lo,hi=world.bbox(box)
log("bbox", [round(v,3) for v in lo],[round(v,3) for v in hi])
def fp():
    import math
    r={}
    for s in ("left","right","palm"):
        nm="finger_"+s if s!="palm" else "palm"
        tf=world._physx.get_rigidbody_transformation(g.path+"/"+nm)
        r[s]=[round(float(v),3) for v in tf["position"]]
    return r
g.move_to((p[0],p[1],hi[2]+0.12),yaw_quat(yaw),speed=1.0)
log("above", fp(), g.width())
g.move_to((p[0],p[1],p[2]+0.004),speed=0.1)
log("down", fp(), g.width(), "box", [round(v,3) for v in world.pose(box)[0]])
g._fingers(-0.006)
for i in range(12):
    world.step(25)
    log(i, "w", round(g.width(),4), "box", [round(v,3) for v in world.pose(box)[0]], fp())

import math
box="product_box_05"
p,q=world.pose(box); yaw=quat_yaw_deg(q); lo,hi=world.bbox(box)
g.open(); g.move_to((p[0],p[1],hi[2]+0.12),yaw_quat(yaw),speed=0.5)
g.move_to((p[0],p[1],p[2]+0.004),speed=0.1); g.close()
def track(target, quat, speed, tag):
    g.move_to(target, quat, speed=speed, wait=False)
    k=0; last=None
    while g.busy:
        world.step(10); k+=1
        tp=g.tcp()[0]; b=world.pose(box)[0]; d=math.dist(tp,b)
        if k%10==0 or d>0.02:
            log(tag, "t",round(world.t,2),"tcp",[round(v,3) for v in tp],"box-tcp",round(d,4),"w",round(g.width(),4))
        if d>0.03: log("DROPPED"); return False
    return True
track((p[0],p[1],hi[2]+0.15),None,0.15,"lift") and track((p[0],p[1],0.80),None,0.2,"up") and track((0.03,-0.73,0.80),yaw_quat(0),0.3,"transit")

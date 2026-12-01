box="product_box_05"
for F in (15, 30, 60):
    p,q=world.pose(box); yaw=quat_yaw_deg(q); lo,hi=world.bbox(box)
    g.open()
    g.move_to((p[0],p[1],hi[2]+0.10),yaw_quat(yaw),speed=0.5)
    g.move_to((p[0],p[1],p[2]+0.004),speed=0.1)
    g.close(force=F)
    w0=g.width()
    g.move_to((p[0],p[1],p[2]+0.15),speed=0.15)
    g.wait(0.5)
    b=world.pose(box)[0]
    log("F",F,"width closed",round(w0,4),"after lift",round(g.width(),4),"box dz",round(b[2]-p[2],3),"tcp-box",round(g.tcp()[0][2]-b[2],3))
    g.move_to((p[0],p[1],p[2]+0.01),speed=0.15)
    g.open(); g.move_to((p[0],p[1],p[2]+0.2),speed=0.5); g.wait(0.5)

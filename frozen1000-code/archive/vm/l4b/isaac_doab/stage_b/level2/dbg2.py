from omni.physx import get_physx_scene_query_interface
sq=get_physx_scene_query_interface()
box="product_box_05"
p,q=world.pose(box); yaw=quat_yaw_deg(q); lo,hi=world.bbox(box)
def hits(center, half=(0.01,0.01,0.01)):
    out=[]
    sq.overlap_box(half, center, (0,0,0,1), lambda h: (out.append(h.rigid_body), True)[1], False)
    return out
log("overlap at box centre", hits(p))
g.move_to((p[0],p[1],hi[2]+0.12),yaw_quat(yaw),speed=1.0)
g.move_to((p[0],p[1],p[2]+0.004),speed=0.1)
tf=world._physx.get_rigidbody_transformation(g.path+"/finger_left")
log("overlap at left finger", hits(tuple(tf["position"]), (0.005,0.005,0.005)))
# close in small steps of target
for w in (0.075,0.07,0.065,0.06):
    g._fingers(w/2); world.step(100)
    log("target", w, "width", round(g.width(),4), "box", [round(v,3) for v in world.pose(box)[0]])
g.open(); 
# press down on box top with palm/fingers
g.move_to((p[0],p[1]+0.0,hi[2]+0.08),speed=0.2)
g._fingers(0.0); world.step(200)
g.move_to((p[0],p[1],hi[2]+0.005),speed=0.05)
log("pressing fingertips on top: box", [round(v,3) for v in world.pose(box)[0]])

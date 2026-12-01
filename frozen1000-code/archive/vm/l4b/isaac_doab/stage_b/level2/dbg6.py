from omni.physx import get_physx_scene_query_interface
sq=get_physx_scene_query_interface()
for c in [(0.23,-0.33,0.8),(0.15,-0.45,0.8),(0.3,-0.2,0.8),(0.1,-0.6,0.8)]:
    out=[]
    sq.overlap_box((0.1,0.1,0.06), c, (0,0,0,1), lambda h: (out.append(h.collision), True)[1], False)
    log(c, sorted(set(out))[:8])

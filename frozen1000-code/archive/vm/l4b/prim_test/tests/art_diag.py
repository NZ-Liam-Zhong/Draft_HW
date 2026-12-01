import sys, json
sys.path.insert(0, "/home/test/rss/prim_test/lib")
import primitives as P
L = "/root/Robots/base/lid"
ph = world._physx
def show(tag):
    tf = ph.get_rigidbody_transformation(L)
    log("ART", tag, "physx", {k: (list(map(float, v)) if hasattr(v, "__len__") else v) for k, v in tf.items()} if tf else tf,
        "world.pose", world.pose(L))
show("start")
try:
    from omni.physx import get_physx_interface
    import omni.physx as _ox
    log("physx attrs", [a for a in dir(get_physx_interface()) if "artic" in a.lower() or "link" in a.lower()][:40])
except Exception as e:
    log("err", e)
try:
    import omni.physics.tensors as T
    log("tensors ok", [a for a in dir(T) if "create" in a.lower()][:10])
except Exception as e:
    log("tensors err", e)
r = P.hinge(g, world, L, 1.5)
log("RESULT", json.dumps(r))
show("end")

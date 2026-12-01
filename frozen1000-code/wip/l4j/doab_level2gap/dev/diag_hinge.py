# diag_hinge.py: why does hinge_arc find no push pose? For $DIAG_BODY / $DIAG_JOINT: panel geometry and, per
# candidate pose, palm-clear / pads-clear with the blocking bodies; also the width pinches.
import json as _json, math as _m, os as _os, sys as _sys
_sys.path[:0] = [_os.path.expanduser("~/rss/isaac_doab/level2"), _os.path.expanduser("~/rss/l2gap_dev/code")]
import primitives as P  # noqa: E402
import mech_prims as MP  # noqa: E402
from pxr import UsdPhysics  # noqa: E402
J = _os.environ.get("DIAG_JOINT")
body = None
for p in world._stage.Traverse():  # noqa: F821
    if p.GetName() == J and (p.IsA(UsdPhysics.RevoluteJoint)):
        body = str(UsdPhysics.Joint(p).GetBody1Rel().GetTargets()[0])
prim, is1 = P._joint_of(world, body, ("PhysicsRevoluteJoint",))  # noqa: F821
jg = P._JointGeo(world, prim, is1)  # noqa: F821
axis, pivot = jg.axis_w()
pan = MP._panel(world, body, axis, pivot)  # noqa: F821
tgt = float(_os.environ.get("DIAG_TARGET", "0"))
v = jg.value()
s_body = (1.0 if tgt > v else -1.0) * jg.sign
out = {"body": body, "value": round(v, 4), "limits": jg.limits, "axis": [round(x, 3) for x in axis],
       "pivot": [round(x, 3) for x in pivot], "R": round(pan["R"], 4), "half_t": round(pan["half_t"], 4),
       "ru": [round(x, 3) for x in pan["ru"]], "lext": [round(x, 4) for x in world.local_extent(body)[1]],  # noqa: F821
       "poses": [], "ctr": [round(x, 4) for x in pan["ctr"]], "t_dir": [round(x, 3) for x in pan["t"]],
       "w_ax": round(pan.get("w_ax", 0), 4), "s_body": s_body, "sign": jg.sign}
try:
    import numpy as _np
    _pts = _np.asarray(world.points(body))  # noqa: F821
    out["pts_lo"], out["pts_hi"], out["n_pts"] = _pts.min(0).round(4).tolist(), _pts.max(0).round(4).tolist(), len(_pts)
except Exception as _e:  # noqa: BLE001
    out["pts_err"] = str(_e)
for _nm in ("table", "Table"):
    pass
def hits(tcp, q, w, ign, palm_only):
    bx = P._boxes(tcp, q, w)
    res = []
    for c, h, qq in (bx[:1] if palm_only else bx):
        res += world.overlap(c, h, qq, ignore=("/World/Doab",) + tuple(ign))  # noqa: F821
    return sorted({x.split("/")[-2] if x.count("/") > 2 else x for x in res})[:4]
for frac in (0.85, 0.7, 0.55, 0.4):
    poses, t = MP._push_poses(world, pan, axis, pivot, s_body, frac)  # noqa: F821
    for tcp, q, kind in poses:
        try:
            _dmin = float(_np.min(_np.linalg.norm(_pts - _np.asarray(tcp), axis=1)))
        except Exception:  # noqa: BLE001
            _dmin = None
        out["poses"].append({"frac": frac, "kind": kind, "tcp": [round(x, 3) for x in tcp], "dmin_pts": _dmin,
                             "palm_hits": hits(tcp, q, 0.0, (), True), "pad_hits": hits(tcp, q, 0.0, (body,), False)})
wp = MP._width_pinches(world, body, axis, pivot, pan)  # noqa: F821
out["width_pinches"] = [{"frac": f, "sgn": sg, "w_open": round(wo, 3), "palm_hits": hits(tcp, q, wo, (), True),
                         "pad_hits": hits(tcp, q, wo, (body,), False)} for tcp, q, wo, w, f, sg in wp[:6]]
log("DIAGHINGE " + _json.dumps(out, default=str))  # noqa: F821

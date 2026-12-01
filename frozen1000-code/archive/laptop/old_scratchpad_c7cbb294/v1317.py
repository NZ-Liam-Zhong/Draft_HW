import json, math
from pathlib import Path
d = Path("egoinfinity__Video_1317d1b38976"); p = d / "staged/twin/scene.py"; s = p.read_text()
reps = [("hoop=ring(.226,.004,.005,z=.506,n=48)", "hoop=ring(.226,.004,.005,z=0,n=48)  # origin re-centred on the hoop (fix 2026-11-12)"),
        ("hoop += [box((.03,.016,.004),(x,0,.506)) for x in [-.212,.212]]", "hoop += [box((.03,.016,.004),(x,0,0)) for x in [-.212,.212]]"),
        ("body(scene,'support_ring',hoop,C,mass=.15,color=W)", "body(scene,'support_ring',hoop,(C[0],C[1],C[2]+.506),mass=.15,color=W)")]
for a, b in reps:
    assert s.count(a) == 1, a; s = s.replace(a, b)
p.write_text(s)
g = json.loads((d / "l1_ref/doability/goal.json").read_text())
pose = g["poses"].get("support_ring")
if pose and len(pose) == 7:
    x, y, z, qx, qy, qz, qw = pose
    # rotate (0,0,.506) by q
    vx = 2 * (qx * qz + qw * qy) * .506; vy = 2 * (qy * qz - qw * qx) * .506; vz = (1 - 2 * (qx * qx + qy * qy)) * .506
    g["poses"]["support_ring"] = [x + vx, y + vy, z + vz, qx, qy, qz, qw]
elif pose:
    g["poses"]["support_ring"] = [pose[0], pose[1], pose[2] + .506]
(d / "goal_recentred.json").write_text(json.dumps(g, indent=1)); print("ok", pose, "->", g["poses"].get("support_ring"))

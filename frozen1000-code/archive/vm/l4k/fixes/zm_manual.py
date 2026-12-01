import json
from pathlib import Path
E = {
 "caryx__EM1-0340": ("z_range=(.007*METRIC_SCALE,", "z_range=(.007*METRIC_SCALE-.002,", "bowl_interior"),
 "caryx__EM1-0616": ("z_range=(.004*S, .104*S)", "z_range=(.004*S-.002, .104*S)", "plate_goal"),
 "egoinfinity__7af68b325b2e4943b5fbde4eb70b8ec1": ("z_range=(.004,.076)", "z_range=(.002,.076)", "organizer_compartment_{i+1} (loop: every compartment)"),
 "egoinfinity__84a4d2c56c7746e5965d0cf58a0c3453": ("z_range=(.004,.10)", "z_range=(.002,.10)", "compartment_{i+1} (loop: every compartment)"),
 "egoinfinity__GX011105_e5c09d71fe07": ("z_range=(.0,.030)))", "z_range=(-.002,.030)))", "lower_socket_{i+1:02d} (loop: every socket)"),
 "openaoe__raw_019feff9-20e7-48d6-ab75-6932fa6c0992_seg_3": ("z_range=(TOP,.045)", "z_range=(TOP-.002,.045)", "assembled_region"),
 "egoinfinity__17877abcdd6843d4aa06c895cf259a96": ("z_range=(.003,.106)", "z_range=(.001,.106)", "container_{i}_inside (loop: every container)"),
 "egoinfinity__GX011082_b6b2f4d785f9": ("z_range=(.004,.260)", "z_range=(.002,.260)", "{name}_inside (loop: every display)"),
}
for sid, (a, b, what) in E.items():
    d = Path.home() / "rss/fixes" / sid; p = d / "staged/twin/scene.py"; s = p.read_text()
    assert s.count(a) == 1, (sid, s.count(a)); p.write_text(s.replace(a, b))
    z = json.loads((d / "ZM_EDITS.json").read_text())
    z["applied"] = [x for x in z["applied"] if "->" in x] + [f"scene.py RegionSpec {what}: {a} -> {b} (hand-placed, same rule)"]
    (d / "ZM_EDITS.json").write_text(json.dumps(z, indent=1)); print(sid, "ok")

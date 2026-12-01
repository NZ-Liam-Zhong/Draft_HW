import json
from pathlib import Path
E = {
 "egoinfinity__febb2c4b6db2463ba44db16ac060e20c": ("scene.py", "z_range=(.006,.12)))", "z_range=(.004,.12)))", "compartment_{bay+1} (loop: every compartment)"),
 "openaoe__raw_019fd7bc-da9c-4297-90b7-633625326660_seg_9": ("scene.py", "z_range=(0.002, 0.054),", "z_range=(0.0, 0.054),", "third_slot_{row+1} (loop: every slot)"),
 "reka__76c672b0-412d-4b36-ab5e-28b985c542ea__t0370": ("bench_dressing.py", "z_range=(.75,1.02)", "z_range=(.748,1.02)", "tested_left_region (in bench_dressing.py)"),
}
for sid, (fn, a, b, what) in E.items():
    d = Path.home() / "rss/fixes" / sid; p = d / "staged/twin" / fn; s = p.read_text()
    assert s.count(a) == 1, (sid, s.count(a)); p.write_text(s.replace(a, b))
    z = json.loads((d / "ZM_EDITS.json").read_text())
    z["applied"] = [x for x in z["applied"] if "->" in x] + [f"{fn} RegionSpec {what}: {a} -> {b} (hand-placed, same rule)"]
    (d / "ZM_EDITS.json").write_text(json.dumps(z, indent=1)); print(sid, "ok", flush=True)

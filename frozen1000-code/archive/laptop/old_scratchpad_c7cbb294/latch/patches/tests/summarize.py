"""One table of every gate per scene: baseline (prod, original), dev exporter on the original, dev on the latch scene."""
import json, sys
from pathlib import Path
O = Path("/home/rss/rss/dev/latch/out")
def j(p):
    try: return json.loads(p.read_text())
    except Exception: return None
out = {}
for s in sorted(O.glob("egoinfinity__*")):
    row = {}
    for tag, d in [("baseline_prod_orig", "isaac_baseline"), ("dev_exporter_orig", "isaac_devexp_orig"), ("dev_latch_scene", "isaac_latch")]:
        ic = j(O / s.name / d / "isaac_check.json") or {}
        man = j(O / s.name / d / "manifest.json") or {}
        r = {k: ic.get(k) for k in ("ok", "strict_ok", "tolerance", "mechanisms_ok", "max_rest_drift_m", "max_start_pose_error_m",
                                    "rigid_bodies_in_stage", "rigid_bodies_parsed_by_physx")}
        for n in ("validation", "roundtrip", "grain_check"):
            x = j(O / s.name / d / f"{n}.json"); r[n] = None if x is None else x.get("ok")
        r["counts_mechanisms"] = (man.get("counts") or {}).get("mechanisms")
        r["latches_in_manifest"] = [m["name"] for m in man.get("mechanisms", []) if m.get("type") == "latch"]
        lat = [m for m in (ic.get("mechanisms") or []) if m.get("type") == "latch"]
        if lat: r["isaac_check_latch"] = lat
        if d == "isaac_latch":
            r["isaac_latch_test"] = (j(O / s.name / d / "isaac_latch_test.json") or {}).get("all_ok")
            r["runtime_in_bundle"] = (O / s.name / d / "rss_latch_runtime.py").is_file()
            st = j(O / s.name / "scene_test.json") or j(O / s.name / "latch_test.json")
            r["rss_scene_test"] = None if st is None else {k: v["ok"] for k, v in st["results"].items()}
        row[tag] = r
    out[s.name] = row
print(json.dumps(out, indent=1, default=str))

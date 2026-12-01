"""One static (USD only, no sim) golden case. usage: static_case.py <toolkit> <cases dir> <spec.json> <out.json>

spec: {"sid", "ops": [...]}; each op one of
  {"op": "state", "key", "mech"}                       mechanism_state now
  {"op": "disable_bonds", "mech"}                      a stick's attachment prims / a seal's joints off
  {"op": "prim_of", "key", "name"}                     resolved prim path
  {"op": "measure", "key", "check"}                    Scene.measure (value, or "UNMEASURABLE")
results: {key: value}."""
import json
import sys
from pathlib import Path

tk, cases, spec_p, out_p = sys.argv[1:5]
sys.path.insert(0, tk)
import level1  # noqa: E402

app = level1.start_app()
import doab_eval as de  # noqa: E402

spec = json.loads(Path(spec_p).read_text())
sid = spec["sid"]
bundle, twin = Path(cases) / sid / f"{sid}__isaac", Path(cases) / sid / f"{sid}__level1"
man = json.loads((bundle / "manifest.json").read_text())
stage = level1.open_stage(bundle / man["stage"], use_context=False)
info = de.load_twin_info(twin, bundle=bundle)
res = {}


def scene():
    return de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=man)


sc = scene()
for op in spec["ops"]:
    k = op.get("key")
    try:
        if op["op"] == "state":
            res[k] = sc.mechanism_state(op["mech"], {})[0]
        elif op["op"] == "disable_bonds":
            d = sc.mech[op["mech"]]
            for a in (d.get("params") or {}).get("attachments") or []:
                p = a if isinstance(a, str) else a.get("path")
                stage.GetPrimAtPath(p).GetAttribute("omniphysics:attachmentEnabled").Set(False)
            for st in (d.get("states") or {}).values():
                for j in st.get("joints") or []:
                    stage.GetPrimAtPath(j).GetAttribute("physics:jointEnabled").Set(False)
            sc = scene()
        elif op["op"] == "apply_goal_points":
            # level1.apply_goal with a deformable_points goal: the points read back as written, strips moved with them
            import numpy as np
            g = json.loads((Path(cases) / sid / op["goal"]).read_text())
            g["_dir"] = str((Path(cases) / sid / op["goal"]).parent)
            log = level1.apply_goal(stage, man, g, sc)
            sc = scene()
            errs, moved = {}, {}
            for nm, spec in (g.get("deformable_points") or {}).items():
                W = np.load(str(Path(g["_dir"]) / spec["file"])).astype(float)
                errs[nm] = float(np.abs(sc.deform_points(sc.deformable_of(nm)) - W).max())
                moved[nm] = (log.get("deformable_points") or {}).get(nm, {}).get("strips_moved")
            res[k] = {"max_err_ok": all(e < 1e-4 for e in errs.values()), "strips_moved": moved, "errors": log.get("errors")}
        elif op["op"] == "apply_goal_carriers":
            # level1.apply_goal places screw carriers on their slides at their screws (z095)
            import numpy as np
            g = json.loads((Path(cases) / sid / op["goal"]).read_text())
            log = level1.apply_goal(stage, man, g, sc)
            sc = scene()
            far = {}
            for d in sc.mech.values():
                cb = ((d.get("params") or {}).get("carrier") or {}).get("body")
                if cb:
                    far[d["name"]] = round(float(np.linalg.norm(sc.usd_pose(cb)[0] - sc.usd_pose(d["bodies"][1])[0])), 4)
            res[k] = {"placed": len(log.get("carriers") or {}), "all_within_5mm": all(v <= 0.005 for v in far.values()),
                      "errors": log.get("errors")}
            res[k + "_dist"] = far
        elif op["op"] == "prim_of":
            res[k] = sc.prim_of(op["name"])
        elif op["op"] == "measure":
            r = sc.measure(op["check"])
            um = (r.get("detail") or {}).get("unmeasurable")
            res[k] = "UNMEASURABLE" if um else r.get("value")
    except de.Unmeasurable:
        res[k] = "UNMEASURABLE"
    except Exception as exc:  # noqa: BLE001
        res[k] = f"ERROR {type(exc).__name__}: {str(exc)[:120]}"
Path(out_p).write_text(json.dumps({"results": res}))
app.close()

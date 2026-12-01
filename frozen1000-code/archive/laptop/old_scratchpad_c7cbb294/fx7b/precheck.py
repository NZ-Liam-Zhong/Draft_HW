"""precheck.py LIST OUTJSONL: per scene in ~/rss/fixes/f7b/cmp/<sid> (isaac, twin, goal.json, crease.json present):
open the stage, apply the L1 goal, inject the crease attributes and run apply_before_attach WITHOUT simulating.
No yielded hinge -> the crease-on stage equals the old one (only unread rss:crease:* attributes differ), so the
crease-on Level 1 is the old Level 1 by construction. One app for all scenes."""
import sys, json, os, traceback
from pathlib import Path
F = Path(__file__).resolve().parent
sys.path.insert(0, str(F / "pkg")); sys.path.insert(0, str(F / "lvl1")); sys.path.insert(1, os.path.expanduser("~/rss/isaac_doab"))
import level1 as L1
app = L1.start_app(None)
from pxr import Sdf
import doab_eval as de
from rss_isaac_export import crease_runtime as CR, crease as C
out = open(sys.argv[2], "a")
for line in open(sys.argv[1]):
    if not line.strip(): continue
    grp, sid = line.split()
    D = F / "cmp" / sid
    row = {"sid": sid, "grp": grp}
    try:
        cj = json.load(open(D / "crease.json")); row["sheets"] = len(cj["sheets"]); row["unmatched"] = cj["unmatched"]
        if cj["sheets"]:
            bundle, twin = D / "isaac", D / "twin"
            manifest = json.loads((bundle / "manifest.json").read_text())
            goal = json.loads((D / "goal.json").read_text()); goal.setdefault("_dir", str(D))
            info = de.load_twin_info(twin, bundle=bundle)
            stage = L1.open_stage(bundle / manifest["stage"], False)
            pre = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=manifest)
            L1.apply_goal(stage, manifest, goal, pre)
            for path, v in cj["sheets"].items():
                prim = stage.GetPrimAtPath(path)
                for attr, val in ((C.ATTR_YIELD, v["y"]), (C.ATTR_RATE, v["rate"]), (C.ATTR_RECOVERY, v["rec"])):
                    prim.CreateAttribute(attr, Sdf.ValueTypeNames.Float).Set(val)
                prim.CreateAttribute(C.ATTR_FLAT, Sdf.ValueTypeNames.Bool).Set(v["flat"])
            rep = CR.apply_before_attach(stage)
            row["creased"] = [(r.get("path", "").rsplit("/", 1)[-1], r.get("yielded")) for r in rep]
        else:
            row["creased"] = []
    except Exception as e:
        row["error"] = f"{type(e).__name__}: {e}"; traceback.print_exc()
    out.write(json.dumps(row) + "\n"); out.flush(); print("PRE", json.dumps(row), flush=True)
app.close()

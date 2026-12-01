import json, os, sys, tempfile
from pathlib import Path
# e_run.py (l1eval tools; not part of the toolkit): DOAB_ERUN_DIR, else ~/rss/l1eval/tools
_c = [os.environ.get("DOAB_ERUN_DIR"), os.path.expanduser("~/rss/l1eval/tools"), str(Path(__file__).resolve().parent.parent / "deps")]
sys.path.insert(0, next(c for c in _c if c and os.path.exists(os.path.join(c, "e_run.py"))))
import e_run
box = {"frame": "/World/asset_0003/authored/base_link", "xy_ranges": [-0.05, -0.05, 0.05, 0.05], "z_range": [0.0, 0.03]}
info = {"objects": {"bin": {"asset_root": "/World/asset_0003", "body_prim": "/World/asset_0003/authored/base_link",
                            "world_origin": [0.2, 0.1, 0.8]},
                    "cup": {"asset_root": "/World/asset_0001", "body_prim": "/World/asset_0001/authored/base_link",
                            "world_origin": [0.0, 0.0, 0.8]}}}
checks = [{"measure": "containment", "args": {"a": "/World/asset_0001/authored/base_link", "b": box}, "op": ">=", "value": 0.9},
          {"measure": "containment", "args": {"a": "cup", "b": "named_region"}, "op": ">=", "value": 0.9}]
d = Path(tempfile.mkdtemp()); (d / "doab").mkdir()
(d / "doab/task_rss.json").write_text(json.dumps({"success": {"checks": checks}}))
(d / "doab/doab_info.json").write_text(json.dumps(info))
start = {"checks": [{"pass": False}, {"pass": False}]}
try:
    gs = e_run.goals(d, start)
    g = json.loads(gs[0].read_text()) if gs else {}
    ok = bool(gs) and list(g.get("poses", {})) == ["cup"] and abs(g["poses"]["cup"][0] - 0.2) < 1e-6
    print("ERUNTEST check without pred_args derives subject/support, named-region check skipped", "PASS" if ok else f"FAIL {g}")
except Exception as e:
    print("ERUNTEST check without pred_args derives subject/support, named-region check skipped", f"FAIL {type(e).__name__}: {e}")
checks[0]["args"]["a"] = "/World/nowhere"
(d / "doab/task_rss.json").write_text(json.dumps({"success": {"checks": checks}}))
try:
    gs = e_run.goals(d, start)
    print("ERUNTEST underivable check is skipped, not a crash", "PASS" if gs == [] else f"FAIL {gs}")
except Exception as e:
    print("ERUNTEST underivable check is skipped, not a crash", f"FAIL {type(e).__name__}: {e}")

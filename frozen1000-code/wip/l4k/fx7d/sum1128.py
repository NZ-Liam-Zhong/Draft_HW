import json, sys
from pathlib import Path
for d in sys.argv[1:]:
    d = Path(d)
    pr = json.loads((d / "pack_result.json").read_text()) if (d / "pack_result.json").exists() else {}
    l1 = json.loads(((d / "level1" / "level1_result.json" if (d / "level1").exists() else d / "level1_result.json")).read_text()) if ((d / "level1" / "level1_result.json" if (d / "level1").exists() else d / "level1_result.json")).exists() else {}
    print("==", d.name, "gate", pr.get("gate", {}).get("pass") if isinstance(pr.get("gate"), dict) else pr.get("gate"))
    for c in l1.get("checks", []):
        print("  ", c["check"].get("fn"), c["check"].get("args"), c.get("value"), c.get("pass"))
    for k in ("stable", "checks_pass", "pass", "deformable_goal_ok", "deformable_goal_vs_written", "volume_bind_pose"):
        print("  ", k, json.dumps(l1.get(k))[:600])

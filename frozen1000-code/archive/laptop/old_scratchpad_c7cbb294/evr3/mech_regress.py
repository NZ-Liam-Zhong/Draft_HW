"""Regression: seal open/closed and stick stuck/peeled read from the stage (USD only, no sim).
usage: mech_regress.py <toolkit dir> <twins dir> <scene>:<mech> ...  -> prints 'mech before after' and PASS/FAIL."""
import sys, json
from pathlib import Path
tk = sys.argv[1]; sys.path.insert(0, tk)
import level1
app = level1.start_app()
import doab_eval as de
from pxr import Usd
W = Path(sys.argv[2]); ok = True
for item in sys.argv[3:]:
    scene_id, mname = item.split(":")
    bundle, twin = W / f"{scene_id}__isaac", W / f"{scene_id}__level1"
    man = json.loads((bundle / "manifest.json").read_text())
    stage = level1.open_stage(bundle / man["stage"], use_context=False)
    info = de.load_twin_info(twin, bundle=bundle)
    sc = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=man)
    d = sc.mech[mname]; typ = d["type"]
    before, det0 = sc.mechanism_state(mname, {})
    # break the bond the way the sim does: a seal's closed-state joints off; a stick's attachment(s) off
    if typ == "seal":  # starts open (joints off, strips apart): must read open; closing needs the sim (level1 goal)
        print("MECHTEST", typ, scene_id[-12:], mname, before, "PASS" if before == "open" else "FAIL", det0.get("mode"))
        ok &= before == "open"
        continue
    else:
        att = d["params"]["attachments"]
        for a in att:
            p = a if isinstance(a, str) else a.get("path")
            stage.GetPrimAtPath(p).GetAttribute("omniphysics:attachmentEnabled").Set(False)
    sc2 = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=man)
    after, det1 = sc2.mechanism_state(mname, {})
    exp = ("closed", "open") if typ == "seal" else ("stuck", "peeled")
    good = (before, after) == exp
    ok &= good
    print("MECHTEST", typ, scene_id[-12:], mname, before, "->", after, "PASS" if good else "FAIL", det1.get("mode"))
print("MECHTEST_ALL", "PASS" if ok else "FAIL")
app.close()

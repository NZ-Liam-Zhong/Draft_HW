"""Name regression (USD only): every containment check against a named region measures (not unmeasurable), and
exact names win over prefix namesakes. usage: name_regress.py <toolkit> <twins dir> <sid>[:name=/expected/path] ..."""
import sys, json
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import level1
app = level1.start_app()
import doab_eval as de
W = Path(sys.argv[2]); ok = True
for item in sys.argv[3:]:
    sid, _, want = item.partition(":")
    bundle, twin = W / f"{sid}__isaac", W / f"{sid}__level1"
    man = json.loads((bundle / "manifest.json").read_text())
    stage = level1.open_stage(bundle / man["stage"], use_context=False)
    info = de.load_twin_info(twin, bundle=bundle)
    sc = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=man)
    if want:
        name, path = want.split("=")
        got = sc.prim_of(name)
        good = got == path; ok &= good
        print("NAMETEST", sid[-12:], name, got, "PASS" if good else f"FAIL (want {path})")
        continue
    regs = info.get("regions") or {}
    checks = (json.loads((twin / "task.json").read_text()).get("success") or {}).get("checks") or []
    n = 0
    for c in checks:
        b = (c.get("args") or {}).get("b")
        if c.get("measure") == "containment" and isinstance(b, str) and b in regs:
            n += 1
            r = sc.measure(c)
            um = (r.get("detail") or {}).get("unmeasurable")
            good = um is None; ok &= good
            print("NAMETEST", sid[-12:], c["args"].get("a"), b, ("value=%s" % r.get("value")) if good else "UNMEASURABLE " + str(um)[:90], "PASS" if good else "FAIL")
    if not n:
        print("NAMETEST", sid[-12:], "no named-region containment checks")
print("NAMETEST_ALL", "PASS" if ok else "FAIL")
app.close()

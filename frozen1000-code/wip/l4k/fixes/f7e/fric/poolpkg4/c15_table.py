"""f7e: 15-scene support-friction comparison table. python3 c15_table.py WORK_DIR [WORK_DIR2 ...]
Per scene: L1 pass and checks passed for old / new / old2, the checks whose verdict differs old->new (and whether old2
also differs from old = noise), worst motion after settle, friction sticks (new export) and their final states."""
import json, sys
from pathlib import Path


def load(p):
    try:
        return json.loads(Path(p).read_text())
    except Exception:  # noqa: BLE001
        return None


def l1(c, v):
    r = load(c / v / "after" / "level1" / "level1_result.json")
    if r is None:
        return None
    ch = [x.get("pass") for x in r.get("checks") or []]
    wm = r.get("worst_motion_after_settle")
    if isinstance(wm, dict):
        wm = wm.get("m", wm.get("value", wm))
    return {"pass": r.get("pass"), "ch": ch, "n_pass": sum(1 for x in ch if x is True), "n": len(ch),
            "worst": wm, "fric": r.get("friction_sticks"), "stable": r.get("stable")}


rows = []
for W in sys.argv[1:]:
    for c in sorted(Path(W).iterdir()):
        if not c.is_dir():
            continue
        res = {v: l1(c, v) for v in ("old", "new", "old2")}
        man = load(c / "new" / "staged" / "isaac" / "manifest.json") or {}
        cnt = man.get("counts") or {}
        o, n, o2 = res["old"], res["new"], res["old2"]
        flips = noise = None
        if o and n:
            flips = [i for i, (a, b) in enumerate(zip(o["ch"], n["ch"])) if a != b]
            if o2:
                noise = [i for i, (a, b) in enumerate(zip(o["ch"], o2["ch"])) if a != b]
        fr = (n or {}).get("fric") or {}
        st = {k.replace("friction__", ""): (v.get("state"), v.get("bonds"), v.get("rows")) for k, v in (fr.get("reports") or {}).items()}

        def f(x):
            return "-" if x is None else f"{'PASS' if x['pass'] else 'fail'} {x['n_pass']}/{x['n']}"

        print(f"{c.name[:60]:60s} old {f(o):10s} new {f(n):10s} old2 {f(o2):10s} | flips old->new {flips} noise(old2) {noise}"
              f" | worst old {(o or {}).get('worst')} new {(n or {}).get('worst')} | sticks {cnt.get('soft_friction_sticks', 0)}"
              f" rows {cnt.get('soft_friction_rows', 0)} final {st}")

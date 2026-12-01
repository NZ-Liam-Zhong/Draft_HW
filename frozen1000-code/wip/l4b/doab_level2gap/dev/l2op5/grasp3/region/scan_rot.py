# scan_rot.py: level2gap ops (this VM's work dirs) whose containment target is a frame-attached region / cavity on a
# body that is ROTATED at the start (planner_lib derive_goal used world axes for these). One line per hit.
import json, math, re, sys
from pathlib import Path
R = Path.home() / "rss/doab_level2gap"
TW = Path.home() / "rss/robosimstudio/examples/live/twins"
def ang(q):
    x, y, z, w = q
    return math.degrees(2 * math.acos(min(1.0, abs(w) / (math.sqrt(x*x+y*y+z*z+w*w) or 1))))
for d in sorted(R.glob("*__g*")):
    m = re.match(r"(.+)__g(\d+)$", d.name)
    if not m or not (d / "result.json").exists():
        continue
    sid, k = m.group(1), m.group(2)
    try:
        res = json.loads((d / "result.json").read_text())
        op = res.get("operation") or ""
        if not op.startswith("containment"):
            continue
        mm = re.match(r"containment\s*\S+\s*\S+\s*->\s*(\S+)\s+on\s+(\S+)", op)
        b = mm.group(1) if mm else None
        ti = None
        for t in (TW / f"{sid}__level2gap_g{k}" / "twin_info.json", d / "src/twin/twin_info.json"):
            if t.exists():
                ti = json.loads(t.read_text()); break
        if ti is None or b is None:
            continue
        reg = (ti.get("regions") or {}).get(b)
        frame = None
        if isinstance(reg, dict) and reg.get("frame"):
            frame = reg["frame"]
        elif ((ti.get("bodies") or {}).get(b) or {}).get("cavity"):
            frame = b
        if not frame:
            continue
        sg = json.loads((d / "start_goal.json").read_text())
        q = None
        p = (sg.get("poses") or {}).get(frame)
        if p and len(p) >= 7:
            q = p[3:7]
        else:
            bd = (ti.get("bodies") or {}).get(frame) or {}
            bp = bd.get("pose")
            if bp and len(bp) >= 7:
                q = bp[3:7]
            elif bd.get("quat"):
                q = bd["quat"]
        a = ang(q) if q else None
        print(json.dumps({"op": f"{sid}__g{k}", "b": b, "frame": frame, "rot_deg": None if a is None else round(a, 1),
                          "pass_strict": res.get("pass_strict"), "label": res.get("failure_label")}))
    except Exception as e:
        print(json.dumps({"op": d.name, "error": str(e)[:120]}))

"""a1c_specs.py <scene.py>... : exec each twin with rss.Scene.add recorded (no build); print JSON lines of
fed-pin candidates: rss.stick, and join/snap/plug whose one side is a particle entity (soft part)."""
import sys, json, os, runpy, traceback
import robosimstudio as rss
_S = rss.Scene
REC = []
_orig_add = _S.add
def add(self, *specs, **kw):
    for s in specs:
        REC.append(s)
    try:
        return _orig_add(self, *specs, **kw)
    except Exception:
        return specs[0] if specs else None
_S.add = add
def kind(s):
    return type(s).__name__
def attr(s, *names):
    for n in names:
        v = getattr(s, n, None)
        if v is not None:
            return v
    return None
for path in sys.argv[1:]:
    REC.clear()
    path = os.path.abspath(path)
    sid = os.path.basename(os.path.dirname(path)) if os.path.basename(path) == "scene.py" else os.path.basename(path)[:-3]
    sys.path.insert(0, os.path.dirname(path)); os.chdir(os.path.dirname(path))
    try:
        runpy.run_path(path, run_name="__twin__")
        err = None
    except SystemExit:
        err = None
    except Exception as e:
        err = repr(e)[:200]
    ents = {}
    for s in REC:
        n = getattr(s, "name", None)
        if n is not None and getattr(s, "type", None) not in ("join","snap","plug","stick","seal","screw","button","switch","latch"):
            ents.setdefault(str(n), s)
    out = []
    for s in REC:
        t = getattr(s, "type", None)
        if t not in ("stick", "join", "snap", "plug"):
            continue
        a, b = str(getattr(s, "a", "")), str(getattr(s, "b", ""))
        def info(p):
            e = ents.get(p.partition("/")[0])
            if e is None:
                return {"name": p, "kind": None}
            return {"name": p, "kind": kind(e), "mass": attr(e, "mass"), "density": attr(e, "density"),
                    "half": attr(e, "half"), "radius": attr(e, "radius"), "length": attr(e, "length")}
        out.append({"mech": s.name, "type": t, "a": info(a), "b": info(b), "hold": getattr(s, "hold", None),
                    "break_force": getattr(s, "break_force", None), "reach": getattr(s, "reach", None),
                    "restick": getattr(s, "restick", None), "state": getattr(s, "initial_state", getattr(s, "state", None))})
    sys.__stdout__.write("A1C "+json.dumps({"sid": sid, "err": err, "n_rec": len(REC), "mechs": out}, default=str)+"\n"); sys.__stdout__.flush()

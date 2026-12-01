# instrumented replay: log phone pose / finger width / contact force after every gripper command
_g = grippers[0]
_mv, _op, _cl = _g.move_to, _g.open, _g.close
def _rep(tag):
    p = world.pose("phone")[0]
    log("TRACE", tag, round(world.t, 3), "phone", [round(v, 4) for v in p], "w", round(_g.width(), 4), "F", round(_g.contact_force(), 2) if hasattr(_g, "contact_force") else None)
def move_to(*a, **k):
    r = _mv(*a, **k); _rep("move"); return r
def open_(*a, **k):
    r = _op(*a, **k); _rep("open"); return r
def close(*a, **k):
    r = _cl(*a, **k); _rep("close"); return r
_g.move_to, _g.open, _g.close = move_to, open_, close
exec(compile(open("doability/routine.py").read(), "doability/routine.py", "exec"), globals())

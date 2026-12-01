# builds planner_lib.py (fgrip v11 overlay) from the v10 overlay 5551dafe (itself mkpatch.py on live e482f59c)
s=open('planner_v10_5551dafe.orig.py').read()
def rep(a,b,n=1):
    global s
    assert s.count(a)==n,(a[:70],s.count(a)); s=s.replace(a,b)
rep('''_TIP_TRIM = [0.0]
''','''_TIP_TRIM = [0.0]
# ---- l2op fgrip v11 (2026-11-29) on v10 ----
# (a) close-sweep check: the volume the pads sweep while closing (between the open pads, pad length x pad height,
#     3 mm inside the pad faces) must hold no LOOSE body other than the target. v10 smoke: pads cleared packed neighbours at the open
#     width but a neighbour pencil sat BETWEEN pad and target, so the close caught it (closed 31-36 mm on an 8 mm
#     pencil, pushed the target 5-30 mm). Narrower w_open options of the same grasp (width+10 mm, width+2xclear)
#     survive -> centre pinch.
# (b) wide close: after the close, a jaw width > planned width + max(6 mm, 20 %) means something else is between the
#     pads -> release, mark the grasp tried, retry another (status slip_retry detail wide_close).
# (c) tip-on-support grasps are ranked after every ordinary grasp (fallback only when no v9-type grasp is valid).
_FG_SWEEP = _os_fg.environ.get("FG_SWEEP", "1") == "1"


def _close_sweep_hits(tp, tq, w, ign, name):
    if not _FG_SWEEP:
        return []
    me = obj_path(name)
    t_ = _TIP_TRIM[0]
    t_ = t_ + 0.0015   # + the lowest 1.5 mm (3 mm with the deflation): the target's own (loose) support is not 'between'
    c = tf(tp, tq, (0.0, 0.0, _PAD_CZ + t_ / 2))
    # only LOOSE bodies reaching >= 3 mm inside the open pad faces count (a neighbour touching the target at the
    # narrow openings is grazed/pushed, as in v9; static supports are already judged by the pad checks)
    h = (max(1e-3, _PAD_H[0] - 0.0015), max(1e-3, w / 2 - 0.003), max(1e-3, _PAD_H[2] - t_ / 2 - 0.0015))
    return sorted(x for x in world.overlap(c, h, tq, ignore=ign)
                  if not (x == me or x.startswith(me + "/")) and world.is_dynamic_collider(x))
''')
rep('''    pinned = False
    for k in range(0, 5):
        x = tp + ap * 0.02 * k
        h = hits_gripper(tuple(x), tq, w_open, ign)
        if h:
            return "start:" + h[0], False''','''    pinned = False
    h = _close_sweep_hits(tuple(tp), tq, w_open, ign, name)
    if h:
        return "close_sweep:" + h[0], False
    for k in range(0, 5):
        x = tp + ap * 0.02 * k
        h = hits_gripper(tuple(x), tq, w_open, ign)
        if h:
            return "start:" + h[0], False''')
rep('''        valid.sort(key=lambda c: (bool(c.get("pinned")), c["score"]))''',
    '''        valid.sort(key=lambda c: (bool(c.get("tipsup")), bool(c.get("pinned")), c["score"]))''')
rep('''        log(f"planner: closed widths {[round(w, 4) for w in widths]} lift dz {pz - p_g[2]:.4f} held {held}")
        if not held:''','''        log(f"planner: closed widths {[round(w, 4) for w in widths]} lift dz {pz - p_g[2]:.4f} held {held}")
        wide = [round(w_, 4) for w_, c_ in zip(widths, chosen) if w_ > c_["width"] + max(0.006, 0.2 * c_["width"])]
        if held and wide:
            log(f"fg11: wide close {wide} vs planned {[round(c_['width'], 4) for c_ in chosen]}: something else is between the pads -> retry")
            for gr in gs:
                gr.open(width=min(STROKE, gr.width() + 0.02))
            world.wait(0.5)
            for gr in gs:
                _escape_up(gr, ("/World/Doab",), soft=(obj_path(name),))
            status(object=name, status="slip_retry", attempt=att, detail=f"wide_close {wide}")
            continue
        if not held:''')
open('planner_lib.py','w').write(s)
print('ok')

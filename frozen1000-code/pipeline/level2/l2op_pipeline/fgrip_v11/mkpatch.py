# builds planner_lib.py (fgrip v10 overlay) from live planner_lib e482f59c
import sys,re
s=open('planner_lib_e482f59c.orig.py').read()
def rep(a,b,n=1):
    global s
    assert s.count(a)==n,(a[:60],s.count(a)); s=s.replace(a,b)
rep('_GDBG = {}\n','''_GDBG = {}
# ---- l2op fgrip v10 (2026-11-29, dev overlay on e482f59c; fgrip doability only, not a fleet deploy) ----
# FG_TIPSUP=1: thin parts lying flat get an extra top grasp with the fingertips 0.3 mm above the measured top of the
#   static support under them (fine 0.2 mm probe), not 1.3-3.8 mm above the part's lowest point: a real hand pinches a
#   card/tag/foam sheet with its fingertips sliding on the table. Collision checks for that grasp ignore the lowest
#   (collision inflation + 1.0 mm) of each pad (_TIP_TRIM) so the planned tip contact with the support is not read as a collision; physics
#   (pads, friction, guards) judges the rest.
# FG_GRAZE (m, default 0.003): how far a pad may graze a LOOSE (dynamic) neighbour (packed parts are pushed aside by
#   the pads; static bodies never). The push-force guard (60 N) still stops a jam.
import os as _os_fg
_FG_TIPSUP = _os_fg.environ.get("FG_TIPSUP", "0") == "1"
_FG_GRAZE = float(_os_fg.environ.get("FG_GRAZE", "0.003"))
_TIP_TRIM = [0.0]
TIP_TRIM_M = 0.0010
TIP_CLEAR_M = 0.0003


def _support_top_fine(P, zbot, ign):
    """Top z of the STATIC support under the part's footprint: scan a thin slab (footprint + 15 mm) up from 4 mm below
    the part's lowest point in 0.2 mm steps; the support top is the first height with no static overlap.
    None if static bodies overlap the slab all the way up (walls in the footprint) or nothing is there."""
    lo, hi = P.min(0), P.max(0)
    c = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
    # pass 1: static support, footprint + 15 mm (where the pads go); pass 2 (part in a loose tray/bin): any body
    # directly under the middle 60 % of the part's footprint
    for marg, static in ((0.015, True), (None, False)):
        h = ((hi[0] - lo[0]) / 2 + marg, (hi[1] - lo[1]) / 2 + marg) if marg else (0.3 * (hi[0] - lo[0]), 0.3 * (hi[1] - lo[1]))
        seen = False
        z = zbot - 0.004
        while z < zbot + 0.006:
            hit = [x for x in world.overlap((c[0], c[1], z), (max(h[0], 1e-3), max(h[1], 1e-3), 0.0001), ignore=ign)
                   if not (static and world.is_dynamic_collider(x))]
            if hit:
                seen = True
            elif seen:
                return z
            z += 0.0002
    return None
''')
# pads trimmed at the tip while a tip-on-support grasp is checked / executed
rep('''    out = [(tf(tp, tq, _PALM_C), _PALM_H, tq)]
    for s in (1, -1):
        out.append((tf(tp, tq, (0.0, s * (w / 2 + _PAD_H[1]), _PAD_CZ)), _PAD_H, tq))
    return out''','''    out = [(tf(tp, tq, _PALM_C), _PALM_H, tq)]
    t_ = _TIP_TRIM[0]
    ph = (_PAD_H[0], _PAD_H[1], _PAD_H[2] - t_ / 2) if t_ else _PAD_H
    for s in (1, -1):
        out.append((tf(tp, tq, (0.0, s * (w / 2 + _PAD_H[1]), _PAD_CZ + t_ / 2)), ph, tq))
    return out''')
rep('''                hd = (max(1e-3, h[0] - 0.003), max(1e-3, h[1] - 0.003), h[2] if down else max(1e-3, h[2] - 0.003))''',
'''                g_ = _FG_GRAZE
                hd = (max(1e-3, h[0] - g_), max(1e-3, h[1] - g_), h[2] if down else max(1e-3, h[2] - g_))''')
# candidates
rep('''    rej = _GDBG.setdefault(name, {"min_width": 9.0})
    for kind, gq, yaw in gripper_frames(oy):''','''    rej = _GDBG.setdefault(name, {"min_width": 9.0})
    _sup = None
    if _FG_TIPSUP and float(P[:, 2].max()) - zbot < 0.025:
        try:
            _sup = _support_top_fine(P, zbot, ("/World/Doab", obj_path(name)))
        except Exception:  # noqa: BLE001
            _sup = None
        rej["fg_support_top"] = None if _sup is None else round(_sup, 5)
    tip_tz = set()
    for kind, gq, yaw in gripper_frames(oy):''')
rep('''                tzs.append((0.033, zbot + 0.015 + _M[0] + 0.0008))
''','''                tzs.append((0.033, zbot + 0.015 + _M[0] + 0.0008))
                if _sup is not None and _sup < top_b - 0.0012:
                    _tz = round(_sup + TIP_CLEAR_M + 0.015, 6)
                    tip_tz.add(_tz)
                    tzs.append((0.033, _tz))
''')
rep('''                      if bite < 0.0015:''','''                      if bite < (0.0008 if tz in tip_tz else 0.0015):''')
rep('''"depth": depth, "bite": bite})''','''"depth": depth, "bite": bite, "tipsup": tz in tip_tz})''')
# grasp_ok: trim while checking a tip-on-support candidate
rep('''def grasp_ok(c, ign, goal_info, name):''','''def grasp_ok(c, ign, goal_info, name):
    _t0 = _TIP_TRIM[0]
    _TIP_TRIM[0] = (_M[0] + TIP_TRIM_M) if c.get("tipsup") else 0.0   # collision inflation + 1 mm
    try:
        return _grasp_ok(c, ign, goal_info, name)
    finally:
        _TIP_TRIM[0] = _t0


def _grasp_ok(c, ign, goal_info, name):''')
rep('''    ck = (tuple(ign), name, round(c["w_open"], 6), tuple(_M))''','''    ck = (tuple(ign), name, round(c["w_open"], 6), tuple(_M), _TIP_TRIM[0])''')
# pick_place: trim during approach/close/lift of a tip-on-support grasp, reset afterwards
rep('''def pick_place(step, attempts=4, _keep_margin=False):''','''def pick_place(step, attempts=4, _keep_margin=False):
    try:
        return _pick_place(step, attempts, _keep_margin)
    finally:
        _TIP_TRIM[0] = 0.0


def _pick_place(step, attempts=4, _keep_margin=False):''')
rep('''            return pick_place(step, attempts - att, _keep_margin=True)''','''            return _pick_place(step, attempts - att, _keep_margin=True)''')
rep('''        pa0 = world.pose(name)[0]
        if not all([free_gripper_to(''','''        pa0 = world.pose(name)[0]
        _TIP_TRIM[0] = (_M[0] + TIP_TRIM_M) if any(c.get("tipsup") for c in chosen) else 0.0
        if any(c.get("tipsup") for c in chosen):
            log(f"fg10: tip-on-support grasp (support top {_GDBG.get(name, {}).get('fg_support_top')}, tip clear {TIP_CLEAR_M * 1000:.1f} mm)")
        if not all([free_gripper_to(''')
open('planner_lib.py','w').write(s)
print('ok')

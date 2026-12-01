

# ---- l2d-prof (diagnostic only, not for gating): cumulative wall time per planner function ----
import time as _l2d_time
_L2D_PROF = {}
_L2D_DEPTH = [0]


def _l2d_wrap(fn_name):
    f = globals().get(fn_name)
    if f is None or getattr(f, "_l2d_prof", False):
        return
    def w(*a, **k):
        t0 = _l2d_time.perf_counter()
        top = fn_name == "pick_place" and _L2D_DEPTH[0] == 0
        if fn_name == "pick_place":
            _L2D_DEPTH[0] += 1
        try:
            return f(*a, **k)
        finally:
            dt = _l2d_time.perf_counter() - t0
            s = _L2D_PROF.setdefault(fn_name, [0, 0.0, 0.0])
            s[0] += 1; s[1] += dt; s[2] = max(s[2], dt)
            if fn_name == "pick_place":
                _L2D_DEPTH[0] -= 1
            if fn_name == "grasp_candidates":
                try:
                    print(f"[routine] l2d-prof: grasp_candidates {a[0] if a else ''} {dt:.2f}s", flush=True)
                except Exception:  # noqa: BLE001
                    pass
            if top or fn_name in ("pick_place_two",):
                print("[routine] l2d-prof: " + _json.dumps({n: [v[0], round(v[1], 2), round(v[2], 3)]
                                                          for n, v in sorted(_L2D_PROF.items())}), flush=True)
    w._l2d_prof = True
    globals()[fn_name] = w


for _n in ("pick_place", "grasp_candidates", "grasp_ok", "_inside_self", "_wedge_side", "hits_gripper",
           "world_points", "rrt_connect", "gripper_boxes", "_com_pair", "pick_two_pair", "_surface_samples"):
    _l2d_wrap(_n)

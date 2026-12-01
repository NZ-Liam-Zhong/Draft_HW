"""isaac_check patch (2026-11-06): a soft piece also fails on large MOTION, not only on a drop. Before, a piece that
slid sideways or flew upward passed (one moved 121 km and passed); only a >50 mm drop, non-finite points or not being
simulated failed. Usage: python3 patch_soft_motion.py <isaac_check.py> <strict motion limit in m>"""
import sys
p, tol = sys.argv[1], float(sys.argv[2]); t = open(p).read()
assert "DEFORM_MOTION_TOL_M" not in t
t = t.replace("DEFORM_DROP_TOL_M = 5e-2", f"DEFORM_DROP_TOL_M = 5e-2\nDEFORM_MOTION_TOL_M = {tol!r}  # a soft piece's largest point motion at rest (2026-11-06: before, only drops counted)", 1)
old1 = '''        return all(d["finite"] and (d["simulated"] or d.get("fully_pinned")) and d["lowest_point_drop_m"] < DEFORM_DROP_TOL_M * k'''
old2 = '''            return all(d["finite"] and (d["simulated"] or d["fully_pinned"]) and d["lowest_point_drop_m"] < DEFORM_DROP_TOL_M * k'''
assert old1 in t and old2 in t
t = t.replace(old1, old1 + '''
                   and d.get("max_point_motion_m", 0.0) < DEFORM_MOTION_TOL_M * k''', 1)
t = t.replace(old2, old2 + '''
                       and d.get("max_point_motion_m", 0.0) < DEFORM_MOTION_TOL_M * k''', 1)
t = t.replace('''        report.update(score(report, _rigid_ok, _deform_ok, bool(bodies or deform_report)))''',
              '''        report["deform_motion_tol_m"] = DEFORM_MOTION_TOL_M
        report.update(score(report, _rigid_ok, _deform_ok, bool(bodies or deform_report)))''', 1)
open(p, "w").write(t); print("patched with", tol)

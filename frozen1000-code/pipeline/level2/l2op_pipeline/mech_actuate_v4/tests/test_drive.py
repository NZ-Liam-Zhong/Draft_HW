# v4.7 static test (no Isaac): HandDrive present + wired into twist(); _qfromto maps +x onto the screw axis.
import ast, math, sys
from pathlib import Path
D = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
src = (D / "mech_actuate_routine.py").read_text()
assert "class HandDrive" in src and 'UsdPhysics.DriveAPI.Apply(p, "rotX")' in src
assert "CreateCollisionEnabledAttr().Set(True)" in src and "CreateExcludeFromArticulationAttr().Set(True)" in src
assert 'use_drv and hd["d"].off()' in src and 'TWIST_DRIVE = os.environ.get("MACT_TWIST_DRIVE", "1")' in src
assert 'label != "crack"' in src.split("use_drv = ")[1].split("\n")[0]   # the crack stays an explicit stalled twist
tree = ast.parse(src); want = {"qmul", "conj", "rot", "dot", "cross", "norm", "unit", "perp", "_qfromto"}
ns = {"math": math}
for n in tree.body:
    if isinstance(n, ast.FunctionDef) and n.name in want:
        exec(compile(ast.Module([n], []), "r", "exec"), ns)
for v in [(0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0), (0.3, -0.5, 0.81), (0, 1, 0)]:
    u = ns["unit"](v); q = ns["_qfromto"]((1.0, 0.0, 0.0), u); r = ns["rot"](q, (1.0, 0.0, 0.0))
    assert max(abs(a - b) for a, b in zip(r, u)) < 1e-9, (v, r)
    assert abs(ns["norm"](q) - 1) < 1e-9
print("test_drive OK")
# v4.8: drive sign flip wired (default -1) and turn_dir_ok logged
assert 'DRIVE_SIGN = float(os.environ.get("MACT_DRIVE_SIGN", "-1"))' in src
assert "Set(float(DRIVE_SIGN * sign * w_deg))" in src and '"turn_dir_ok"' in src
print("test_drive v4.8 OK")
# v4.9: twist cap counts the exported thread damping at hand speed; grip clamp + trace wired
assert "def twist_cap(tf, tc, pr)" in src and "self.grip(True)" in src and "self.grip(False)" in src and '"trace": prev.get("trace", [])' in src
ns2 = {"CAP_DAMP": True, "HAND_REV_S": 2.0}
for n in tree.body:
    if isinstance(n, ast.FunctionDef) and n.name == "twist_cap":
        exec(compile(ast.Module([n], []), "r", "exec"), ns2)
tc_ = ns2["twist_cap"]
c795 = tc_(0.12, 1.2, {"isaac": {"turn_damping_nm_s_per_deg": 0.12 / 360}})
assert abs(c795 - 0.54) < 1e-9, c795                       # was 0.36 = exactly the thread's resistance at 2 rev/s
fe636 = tc_(0.03, 0.3, {"isaac": {"turn_damping_nm_s_per_deg": 0.03 / 360}})
assert abs(fe636 - 0.135) < 1e-9, fe636
assert abs(tc_(0.12, 1.2, {}) - 0.36) < 1e-9               # no exported damping -> v4 cap
ns2["CAP_DAMP"] = False; assert abs(tc_(0.12, 1.2, {"isaac": {"turn_damping_nm_s_per_deg": 1}}) - 0.36) < 1e-9
print("test_drive v4.9 OK")

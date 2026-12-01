"""v4.6 (s484): slerp-ramped orientation target for the seal sweep close. Pure-python check of the routine's own helpers.
usage: python3 -I test_slerp.py <dir with mech_actuate_routine.py>"""
import math, sys
src = open(sys.argv[1] + "/mech_actuate_routine.py").read()
a, b = src.index("def qmul("), src.index("def qang(")
ns = {"math": math}; exec(src[a:src.index("\n", b) + 1], ns)
slerp, qang, qmul = ns["slerp"], ns["qang"], ns["qmul"]
assert 'clk["t"] * ROT_RATE / a' in src and '"pre_pose_dr_deg": pre_dr' in src
def axq(ax, deg):
    h = math.radians(deg) / 2; return (ax[0] * math.sin(h), ax[1] * math.sin(h), ax[2] * math.sin(h), math.cos(h))
for deg in (1.0, 30.0, 120.0, 179.0, 179.9):
    q0 = axq((0, 0, 1), 10.0); q1 = qmul(axq((0.6, 0.8, 0), deg), q0)
    for q1s in (q1, tuple(-x for x in q1)):           # same rotation, other hemisphere
        tot = qang(q0, q1s); assert abs(math.degrees(tot) - deg) < 1e-6, (deg, tot)
        assert qang(slerp(q0, q1s, 0.0), q0) < 1e-6 and qang(slerp(q0, q1s, 1.0), q1s) < 1e-6
        prev = -1.0
        for i in range(1, 101):                        # angle from start grows linearly along one arc, never jumps
            u = i / 100; q = slerp(q0, q1s, u); g = qang(q0, q)
            assert abs(sum(x * x for x in q) - 1) < 1e-9 and g > prev and abs(g - u * tot) < 1e-6, (deg, u, g)
            prev = g
print("test_slerp OK")

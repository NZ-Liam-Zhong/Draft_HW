"""v4 control laws without Isaac (1-DOF models), and that the routine carries exactly these laws.
usage: python3 -I test_v4.py <dir with mech_actuate_routine.py>"""
import math, sys
src = open(sys.argv[1] + "/mech_actuate_routine.py").read()
for line in ("want_tq = sign * ii + 0.5 * I_ax / DT * (sign * W_HAND - w)",
             "ii = ii * 0.5 if sw > W_HAND else (min(abs(tq), ii + W_HAND * I_ax / DT) if sw < 0.5 * W_HAND else ii)", "tq = max(-abs(tq), min(abs(tq), want_tq))",
             "me = max(m, m_drag or 0.0); cd = min(me * KD, 0.5 * m / DT)", "f = add(mul(sub(tp, p), me * KP), mul(v, -cd))",
             "for s in (-1, 1):", 'HAND_REV_S = float(os.environ.get("MACT_HAND_REV_S", "2"))'):
    assert line in src, line
DT, KP, KD = 1 / 500, 150.0, 25.0

def bolt(I, tf, tcap, W, secs=60.0, sign=1, I_est=None, tf_real=None):
    """free-running thread, v4.4 governor; PhysX friction tf_real (default tf); returns max speed, final speed (rev/s), time moving"""
    I_est = I if I_est is None else I_est; tf_real = tf if tf_real is None else tf_real; w = 0.0; wmax = 0.0; ii = 0.0; tmov = None
    for i in range(int(secs / DT)):
        t = i * DT; tq = sign * tcap * min(1.0, t); sw = sign * w
        ii = ii * 0.5 if sw > W else (min(abs(tq), ii + W * I_est / DT) if sw < 0.5 * W else ii)
        want = sign * ii + 0.5 * I_est / DT * (sign * W - w); tq = max(-abs(tq), min(abs(tq), want))
        fr = -math.copysign(tf_real, w) if abs(w) > 1e-9 else -math.copysign(min(abs(tq), tf_real), tq)
        w2 = w + (tq + fr) / I * DT; w = 0.0 if abs(w) > 1e-9 and w * w2 < 0 else w2; wmax = max(wmax, abs(w))
        if tmov is None and abs(w) > 0.5 * W: tmov = t
    return wmax / (2 * math.pi), w / (2 * math.pi), tmov

W = 2 * 2 * math.pi
for I in (1.2e-9, 5e-9, 1e-7, 1e-6, 1e-5):          # tri3: PhysX friction 0 .. 3x the twin's tf; never > 4 rev/s, always turns
    for tf in (0.002, 0.03):
        for k in (0.0, 0.1, 1.0, 3.0):
            for sg in (1, -1):
                mx, fin, tm = bolt(I, tf, max(0.09, 4 * tf), W, sign=sg, tf_real=k * tf)
                assert mx < 4.0 and tm is not None and tm < 30.0, (I, tf, k, sg, mx, tm)
# the old free torque on the same bolt: far past the ~25 rev/s an exported thread can follow
assert 0.084 * 0.5 / 1e-7 / (2 * math.pi) > 25   # ramp 1 s to 0.084 N m on I 1e-7, no speed limit
# an inertia estimate 1.9x high is still stable (gain 0.5 I/dt; >2x would oscillate -> v4 reads MassAPI, not a bbox guess)
assert bolt(1e-6, 0.0, 0.084, W, I_est=1.9e-6)[0] < 4.0

def tab(m, m_drag, cap, x0=0.02, secs=2.0):
    """1-D PD on a light tab (own mass m), target 0, start x0; returns first force, max |x| after 0.5 s, final x"""
    me = max(m, m_drag or 0.0); cd = min(me * KD, 0.5 * m / DT); x, v = x0, 0.0; f0 = None; late = 0.0
    for i in range(int(secs / DT)):
        f = -me * KP * x - cd * v; f = max(-cap, min(cap, f)); f0 = f if f0 is None else f0
        v += f / m * DT; x += v * DT
        if i * DT > 1.0: late = max(late, abs(x))
    return f0, late, x
f0, late, xf = tab(0.002, None, 5.0)
assert abs(f0) < 0.01          # old law: 6 mN at 2 cm on a 2 g tab
cap = 5.0; f0, late, xf = tab(0.002, cap / (KP * 0.02), cap)
assert abs(abs(f0) - cap) < 1e-6 and late < 0.003, (f0, late, xf)   # v4: full cap at the pre-pose distance, settles (bounded damping)
print("OK test_v4")
# v4.1 multi-unit close: per-unit stop conditions (no global 'joined' stop for units 2..n)
for line in ("MULTI = len(movs) > 1", "lambda: (not MULTI and state(name) == joined) or near()",
             "if (MULTI or state(name) != joined) and", "at_mated(mv, tf)) if MULTI else (lambda: state(name) == joined)"):
    assert line in src, line
print("test_v4 multi-unit OK")
# v4.2 drag speed governor + blow-up guard (45867f bag_seal_3, de811901 seal_1: strips flung 100-700 m)
for line in ("if norm(vf) > DRAG_VMAX:", "prev[\"fm\"] = min(f_cap, prev.get(\"fm\", 0.0) + DRAG_SLEW * DT)", "if m_drag and norm(w) > DRAG_WMAX:",
             "norm(sub(pose(mov)[0], p0)) > BLOWUP_M", "return run(seconds, each) is not None and not blew", '"blowups": list(BLOWUPS)'):
    assert line in src, line
# 1-D: 2 g tab on a soft film spring (k), drag gain, explicit Euler at 500 Hz; governor keeps |v| near VMAX, no runaway
def gov(m, md, cap, k, vmax, T=3.0, dt=0.002, slew=20.0, tau=0.05, shrink=0.8):
    x, v, xprev, vmx, fm, vf = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0; me = max(m, md); cd = min(me * KD, 0.5 * m / dt); tgt = 0.02
    for i in range(int(T / dt)):
        vm = (x - xprev) / dt if i else 0.0; xprev = x; vf += (vm - vf) * dt / tau
        f = me * KP * (tgt - x) - cd * vm
        if abs(vf) > vmax: fm *= shrink; f = -cd * vm
        else:
            fm = min(cap, fm + slew * dt); f = max(-fm, min(fm, f))
        v += (f - k * x) / m * dt; x += v * dt; vmx = max(vmx, abs(vf))
    return x, vmx
for k in (0.0, 5.0, 50.0, 200.0):
    x, vmx = gov(0.002, 15.0 / (KP * 0.02), 15.0, k, 0.05)
    assert vmx < 0.25 and 0.0 < x < 0.025 and (k > 10 or x > 0.019), (k, x, vmx)   # was 15 m/s in one step without the ramp
print("test_v4 drag governor OK", round(x, 4), round(vmx, 3))
# v4.3: seal close servos hold the anchor (other hand) with the drive force minus the part's weight
assert src.count("6.0 * TX, an if SEAL else None, mdrag(") == 3, "v4.3 anchor hold missing in close servos"
assert "force(anch, mul(sub(f, g), -1))" in src
assert '"anchor_drift_mm": anc_drift' in src
print("test_v4 anchor hold OK")

# v4.5 (s476): zipper-sweep close for multi-unit seals + orientation PD on the dragged inertia
for line in ('SWEEP = os.environ.get("MACT_SEAL_SWEEP", "1") == "1"', "if SEAL and MULTI and SWEEP:", "return sweep_close(r_before, rt_before)",
             "Ie = min(I * me / m, I / (KP * DT * DT)) if m_drag else I", "tv = add(mul(w_err, Ie * KP), mul(w, -min(Ie * KD, 0.5 * I / DT)))",
             "tg = [tfs[j] if (j in order[:n + 1]) else pres[j] for j in range(len(movs))]"):
    assert line in src, line
# rotational PD, dragged inertia clamped to dt*w_n <= 1: stable and settles a 45 deg error for any drag ratio
for ratio in (1.0, 10.0, 833.0, 2500.0, 1e5):
    I = 1e-7; Ie = min(I * ratio, I / (KP * DT * DT)); th, w = math.radians(45), 0.0
    for i in range(int(3.0 / DT)):
        w += (-Ie * KP * th - min(Ie * KD, 0.5 * I / DT) * w) / I * DT; th += w * DT
    assert abs(th) < math.radians(0.5), (ratio, math.degrees(th))
print("v4.5 ok")

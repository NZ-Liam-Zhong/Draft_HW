import sys
p=sys.argv[1]; s=open(p).read()
helper='''

def _l2g_tw(q, qref, ax):
    """signed twist (rad) of q relative to qref about world axis ax (swing-twist)."""
    P = _P()
    d = P._qmul(q, P._conj(qref))
    if d[3] < 0:
        d = tuple(-v for v in d)
    return 2 * math.atan2(P._dot(d[:3], ax), d[3])


def _l2g_log(rec):
    fn = os.environ.get("L2G_TWIST_LOG")
    if fn:
        import json
        with open(fn, "a") as f:
            f.write(json.dumps(rec) + "\\n")

'''
anchor="# -------------------------------------------------------------------------------------------------- screw / knob\n"
assert anchor in s; s=s.replace(anchor, helper+anchor,1)
a1="""    ang, n = 0.0, 0
    states = [sc.state]
    step = math.radians(step_deg)
"""
b1=a1+"""    _qg0 = g.tcp()[1]
    _qs0 = world.pose(sc.b)[1]
    _qa0 = world.pose(sc.a)[1]
    _l2g_log({"ev": "start", "screw": sc.name, "a": sc.a, "b": sc.b, "t": world.t, "state": sc.state, "sgn": sgn,
              "force": force, "pitch": sc.pitch, "tl": sc.tl, "pa": world.pose(sc.a)[0]})
"""
assert a1 in s; s=s.replace(a1,b1,1)
a2="""        g.press(P._mul(Z, -1.0), float(force), max_travel=0.004, speed=0.004)
        world.wait(0.1)
"""
b2="""        _F = g.press(P._mul(Z, -1.0), float(force), max_travel=0.004, speed=0.004)
        world.wait(0.1)
        _Fw = g.contact_force()
"""
assert a2 in s; s=s.replace(a2,b2,1)
a3="""        g.move_to(p_new, q, speed=0.005)
        n += 1
"""
b3=a3+"""        _Fm = g.contact_force()
        _qg = g.tcp()[1]
        _pa, _qa = world.pose(sc.a)
        _l2g_log({"n": n, "t": round(world.t, 3), "cmd_deg": round(math.degrees(ang), 1),
                  "grip_deg": round(math.degrees(_l2g_tw(_qg, _qg0, ax)), 1),
                  "head_deg": round(math.degrees(_l2g_tw(world.pose(sc.b)[1], _qs0, ax)), 1),
                  "part_deg": round(math.degrees(_l2g_tw(_qa, _qa0, ax)), 1),
                  "part_pos": [round(v, 4) for v in _pa], "state": sc.state,
                  "axial_mm": round(1000 * float(sc.last.get("axial_m", 0.0)), 3),
                  "F_press": round(_F or 0.0, 2), "F_wait": round(_Fw, 2), "F_after_move": round(_Fm, 2),
                  "tcp_z": round(P._dot(g.tcp()[0], ax), 5), "head_z": round(P._dot(geo.head, ax), 5)})
"""
assert a3 in s; s=s.replace(a3,b3,1)
open(p,'w').write(s)
print("ok")

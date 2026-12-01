"""fixer1f: START mode lays the bag on its OWN flat rest at the prim placement (the export's start film is crumpled by
the brackets on top: a rigid fit of the rest onto it tilted the bag 26 deg), and the gate's film normal is referenced to
the state that becomes the start (the evaluator on the new bundle refers it to that bundle's start points)."""
import sys
p = sys.argv[1]
s = open(p).read()
def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (old[:80], s.count(old))
    s = s.replace(old, new)
rep('''        F = (Rw - Rw.mean(0)) @ Rot.T + P.mean(0)
''', '''        F = (Rw - Rw.mean(0)) @ Rot.T + P.mean(0)
        if a.start:
            F = Rw.copy()  # START mode: the flat rest shape where the prim places it (no fit to the export's crumpled start)
''')
rep('''        dz = float(np.median((P[bot] - F[bot]) @ n))
''', '''        dz = float(np.median((P[bot] - F[bot]) @ n)) if not a.start else 0.0
''')
rep('''    live.deform_ref = pre.deform_ref
    for name, state in ((gl.get("device_states") or {}).items()):
        live.set_device_state(name, state)
    hz =''', '''    live.deform_ref = pre.deform_ref
    if a.start:  # the film normal from the tent start (it becomes the bundle's start), not the crumpled export start
        live.deform_ref = {**pre.deform_ref, **{pre.deformable_of(b): np.asarray(P_, float) for b, P_ in new_points.items()}}
    for name, state in ((gl.get("device_states") or {}).items()):
        live.set_device_state(name, state)
    hz =''')
rep('''        live.deform_ref = pre.deform_ref
        for name, state in ((gl.get("device_states") or {}).items()):
            live.set_device_state(name, state)
        rig = sorted(pre.rigid)''', '''        live.deform_ref = {**pre.deform_ref, **{dps[b]: np.asarray(Wb, float) for b, Wb in W.items()}}
        for name, state in ((gl.get("device_states") or {}).items()):
            live.set_device_state(name, state)
        rig = sorted(pre.rigid)''')
open(p, "w").write(s)
print("patched2")

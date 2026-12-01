p = "work/usd_export.py"; s = open(p).read()
def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (old[:80], s.count(old))
    s = s.replace(old, new)
rep('''# ----------------------------------------------------------------- small math''',
'''SCREW_LIGHT_INERTIA = 1e-7
"""A screw lighter than this about its axis [kg m^2] (a few grams of terminal screw) gets a stiffer threaded
chain: PhysX's slide/turn/gear around a 1.5 g, 0.5 mm-pitch screw (I = 7.7e-9) leaves micron errors on the slide
that the gear (-720000 deg/m) turns into rotation -- 0.029 rad at rest in 1.5 s (2026-11-07, 019fd4de; the same
with the screw's joint deleted from the asset by hand), over the gate's 0.02 rad; damping x100 changed nothing."""

SCREW_LIGHT_ITERATIONS = 64
"""solverPositionIterationCount on such a screw and its carrier (alone: 0.014 rad; the island's default is 32)."""

SCREW_CARRIER_MIN_INERTIA = 1e-6
"""Such a carrier's rotational inertia floor [kg m^2]. The carrier is fictitious (no collider, no gravity, its
rotation locked to the hole by the slide); its inertia only conditions the chain. With the iterations: 0.008 rad."""


# ----------------------------------------------------------------- small math''')
rep('''        cm = UsdPhysics.MassAPI.Apply(cprim)
        cm.CreateMassAttr(max(mass_b, 1e-3))
        cm.CreateDiagonalInertiaAttr(Gf.Vec3f(*([max(i_axis, 1e-9)] * 3)))
        cprim.AddAppliedSchema("PhysxRigidBodyAPI")
        cprim.CreateAttribute("physxRigidBody:disableGravity", Sdf.ValueTypeNames.Bool).Set(True)''',
'''        cm = UsdPhysics.MassAPI.Apply(cprim)
        cm.CreateMassAttr(max(mass_b, 1e-3))
        light = i_axis < SCREW_LIGHT_INERTIA
        c_inertia = max(i_axis, 1e-9, SCREW_CARRIER_MIN_INERTIA if light else 0.0)
        cm.CreateDiagonalInertiaAttr(Gf.Vec3f(*([c_inertia] * 3)))
        cprim.AddAppliedSchema("PhysxRigidBodyAPI")
        cprim.CreateAttribute("physxRigidBody:disableGravity", Sdf.ValueTypeNames.Bool).Set(True)
        if light:
            # a gram-scale screw: a stiffer threaded chain (SCREW_LIGHT_INERTIA); seated_0's break limits, if its
            # hole is an articulation link, are scaled by this count too (_articulation_break_limits)
            for prim in (bprim, cprim):
                prim.CreateAttribute("physxRigidBody:solverPositionIterationCount", Sdf.ValueTypeNames.Int).Set(
                    SCREW_LIGHT_ITERATIONS)
            self.counts["screws_light_stiffened"] += 1''')
open(p, "w").write(s); print("exporter patched")

"""apply_patch01.py <usd_export.py>: seal strips without colliders (explicit mass/inertia). Edits the file in place."""
import sys

path = sys.argv[1]
s = open(path).read()


def sub(old, new):
    global s
    assert s.count(old) == 1, ("not found once", old[:80])
    s = s.replace(old, new)


sub('''    SEAL_STRIP_HALF_THICKNESS = 7.5e-4
    SEAL_ZIP_IN_S = 0.2
''', '''    SEAL_STRIP_HALF_THICKNESS = 7.5e-4
    SEAL_ZIP_IN_S = 0.2
    SEAL_STRIP_COLLIDES = False
    """A seal's strips carry no collider (dev/seal 2026-11-07): their box is a visual guide, mass and inertia authored.
    PhysX's breakForce counts every constraint force on the closed joint, contact pushes included, and the strips are
    pinned to the lips by attachments: strip boxes (two node rows deep + 1 mm, tilted with the lips) that started inside
    a neighbour pouch's strips (stacked pouches, up to 4.1 mm) or inside the table (3.3 mm) were pushed out against
    their lips and the 1.5 N joints broke at rest (egoinfinity__043d8f03: 5 of 8 closed seals, 2.7-7.3 mm; rest loads of
    3-6+ N by a breakForce sweep). RoboSimStudio's seal has no bodies (node ties): the bag's cloth carries the contact,
    as there. RSS_SEAL_STRIP_COLLIDE=1 restores colliding strips."""
''')

sub('''        half_t = self.SEAL_STRIP_HALF_THICKNESS
        UsdPhysics.FilteredPairsAPI.Apply(self.stage.GetPrimAtPath(bag))''', '''        half_t = self.SEAL_STRIP_HALF_THICKNESS
        import os as _os
        collides = bool(int(_os.environ.get("RSS_SEAL_STRIP_COLLIDE", "1" if self.SEAL_STRIP_COLLIDES else "0") or 0))
        UsdPhysics.FilteredPairsAPI.Apply(self.stage.GetPrimAtPath(bag))''')

sub('''                mass = UsdPhysics.MassAPI.Apply(prim)
                mass.CreateMassAttr(self.SEAL_STRIP_MASS)
                prim.AddAppliedSchema("PhysxRigidBodyAPI")
                prim.CreateAttribute("physxRigidBody:enableCCD", Sdf.ValueTypeNames.Bool).Set(False)
                cube = UsdGeom.Cube.Define(self.stage, f"{body}/collider")
                cube.CreateSizeAttr(2.0)
                cube.AddScaleOp().Set(Gf.Vec3f(*map(float, half)))
                cube.CreateDisplayColorAttr([Gf.Vec3f(0.22, 0.24, 0.27)])
                UsdPhysics.CollisionAPI.Apply(cube.GetPrim())
                filtered.AddTarget(Sdf.Path(body))''', '''                mass = UsdPhysics.MassAPI.Apply(prim)
                mass.CreateMassAttr(self.SEAL_STRIP_MASS)
                # the box's own inertia, authored: without a collider PhysX has no shape to derive it from
                m_s = float(self.SEAL_STRIP_MASS)
                ha, hb, hc = (float(v) for v in half)
                mass.CreateDiagonalInertiaAttr(Gf.Vec3f(m_s / 3.0 * (hb * hb + hc * hc), m_s / 3.0 * (ha * ha + hc * hc),
                                                        m_s / 3.0 * (ha * ha + hb * hb)))
                mass.CreateCenterOfMassAttr(Gf.Vec3f(0.0, 0.0, 0.0))
                mass.CreatePrincipalAxesAttr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
                prim.AddAppliedSchema("PhysxRigidBodyAPI")
                prim.CreateAttribute("physxRigidBody:enableCCD", Sdf.ValueTypeNames.Bool).Set(False)
                cube = UsdGeom.Cube.Define(self.stage, f"{body}/collider")
                cube.CreateSizeAttr(2.0)
                cube.AddScaleOp().Set(Gf.Vec3f(*map(float, half)))
                cube.CreateDisplayColorAttr([Gf.Vec3f(0.22, 0.24, 0.27)])
                if collides:
                    UsdPhysics.CollisionAPI.Apply(cube.GetPrim())
                    filtered.AddTarget(Sdf.Path(body))
                else:
                    self.counts["seal_strips_without_collider"] += 1''')

sub('''            UsdPhysics.FilteredPairsAPI.Apply(self.stage.GetPrimAtPath(body_paths[(k, "top")])).CreateFilteredPairsRel(
            ).AddTarget(Sdf.Path(body_paths[(k, "bottom")]))''', '''            if collides:
                UsdPhysics.FilteredPairsAPI.Apply(self.stage.GetPrimAtPath(body_paths[(k, "top")])).CreateFilteredPairsRel(
                ).AddTarget(Sdf.Path(body_paths[(k, "bottom")]))''')

sub('''            "strip": {"mass_kg": self.SEAL_STRIP_MASS, "half_thickness_m": half_t},''',
    '''            "strip": {"mass_kg": self.SEAL_STRIP_MASS, "half_thickness_m": half_t, "collides": collides},''')

sub('''            f"{spec.break_force} N (re-closed by the rss_mechanisms controller)")''',
    '''            f"{spec.break_force} N (re-closed by the rss_mechanisms controller)"
            + ("" if collides else "; the strips have no collider (the bag's cloth carries the contact)"))''')

open(path, "w").write(s)
print("patched", path)

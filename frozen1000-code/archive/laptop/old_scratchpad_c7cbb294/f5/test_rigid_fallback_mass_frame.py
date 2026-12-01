"""Rigid fallback must reset the mass frame to the schema fallbacks, never value-block it (eval_1__a176627b, 2026-11-13).

A value-blocked physics:centerOfMass / physics:diagonalInertia resolves to no value at all; PhysX then built the actor from
undefined mass-frame data (corrupt kinematic pose, NaN on the first dynamic step)."""
import math

import pytest

pytest.importorskip('pxr')
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics

from tools import native_rigid_fallback as fallback


def towel_stage():
    stage = Usd.Stage.CreateInMemory()
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z); UsdGeom.SetStageMetersPerUnit(stage, 1.)
    root = UsdGeom.Xform.Define(stage, '/World/asset_0').GetPrim()
    mesh = UsdGeom.Mesh.Define(stage, '/World/asset_0/authored/base_link/visual')
    pts = [Gf.Vec3f(x, y, z) for x in (0, .2) for y in (0, .1) for z in (0, .02)]
    mesh.CreatePointsAttr(pts); mesh.CreateFaceVertexCountsAttr([4] * 6)
    mesh.CreateFaceVertexIndicesAttr([0, 1, 3, 2, 4, 6, 7, 5, 0, 4, 5, 1, 2, 3, 7, 6, 0, 2, 6, 4, 1, 5, 7, 3])
    # The soft source carries its own mass frame, which the fallback has to clear.
    mass = UsdPhysics.MassAPI.Apply(root)
    mass.CreateCenterOfMassAttr(Gf.Vec3f(.1, .05, .01)); mass.CreateDiagonalInertiaAttr(Gf.Vec3f(1e-4, 2e-4, 3e-4))
    stage.SetEditTarget(stage.GetSessionLayer())
    return stage


def test_mass_frame_is_schema_fallback_not_value_block():
    stage = towel_stage()
    receipt = fallback.author(stage, '/World/asset_0', .05, object_id='green_towel', physics_type='cloth', reason='test')
    root = stage.GetPrimAtPath('/World/asset_0')
    for name in ('physics:centerOfMass', 'physics:diagonalInertia'):
        attr = root.GetAttribute(name)
        assert not attr.GetResolveInfo().ValueIsBlocked(), name
        assert attr.Get() is not None, name
    com = root.GetAttribute('physics:centerOfMass').Get()
    assert all(math.isinf(c) and c < 0 for c in com)                       # schema fallback: compute from colliders
    assert tuple(root.GetAttribute('physics:diagonalInertia').Get()) == (0., 0., 0.)
    flat = stage.GetSessionLayer().ExportToString()
    assert 'centerOfMass = None' not in flat and 'diagonalInertia = None' not in flat
    assert fallback.verify(stage, [receipt])


def test_verify_rejects_value_blocked_mass_frame():
    stage = towel_stage()
    receipt = fallback.author(stage, '/World/asset_0', .05, object_id='green_towel', physics_type='cloth', reason='test')
    stage.GetPrimAtPath('/World/asset_0').GetAttribute('physics:centerOfMass').Block()
    assert not fallback.verify(stage, [receipt])

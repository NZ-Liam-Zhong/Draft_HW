import sys, types
from pxr import Usd, UsdGeom, UsdPhysics, Sdf
# stub PhysxSchema.PhysxRigidBodyAPI with plain attributes (Isaac's schema names)
class _API:
    def __init__(s, p): s.p = p
    @staticmethod
    def Apply(p): return _API(p)
    def GetSolverPositionIterationCountAttr(s): return s.p.GetAttribute("physxRigidBody:solverPositionIterationCount")
    def GetSolverVelocityIterationCountAttr(s): return s.p.GetAttribute("physxRigidBody:solverVelocityIterationCount")
    def CreateSolverPositionIterationCountAttr(s, v): a = s.p.CreateAttribute("physxRigidBody:solverPositionIterationCount", Sdf.ValueTypeNames.UInt); a.Set(v); return a
    def CreateSolverVelocityIterationCountAttr(s, v): a = s.p.CreateAttribute("physxRigidBody:solverVelocityIterationCount", Sdf.ValueTypeNames.UInt); a.Set(v); return a
import pxr; m = types.ModuleType("pxr.PhysxSchema"); m.PhysxRigidBodyAPI = _API; sys.modules["pxr.PhysxSchema"] = m; pxr.PhysxSchema = m
import os
os.environ["MACT_SCENE_VARIANT"] = "iters_x4"; os.environ["MACT_ONLY"] = "s1"
stage = Usd.Stage.CreateInMemory()
for b in ("/root/bolt", "/root/plate"):
    UsdPhysics.RigidBodyAPI.Apply(UsdGeom.Xform.Define(stage, b).GetPrim())
stage.GetPrimAtPath("/root/plate").CreateAttribute("physxRigidBody:solverPositionIterationCount", Sdf.ValueTypeNames.UInt).Set(16)
manifest = {"mechanisms": [{"name": "s1", "bodies": ["/root/bolt", "/root/plate"]}]}; log = {}
exec(open(sys.argv[1]).read())
it = {e["body"]: e for e in log["triage_scene"]["iters"]}
assert it["/root/bolt"]["pos"] == [4, 16] and it["/root/bolt"]["vel"] == [1, 4], it
assert it["/root/plate"]["pos"] == [16, 64], it
assert stage.GetSessionLayer().GetPrimAtPath("/root/bolt") is not None
assert stage.GetRootLayer().GetPrimAtPath("/root/bolt").GetAttributeAtPath("/root/bolt.physxRigidBody:solverPositionIterationCount") is None
print("PASS iters_x4")

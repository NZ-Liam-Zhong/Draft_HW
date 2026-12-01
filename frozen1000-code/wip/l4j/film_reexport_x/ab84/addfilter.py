# TEST: add the candidate exporter's case_snap element filter (same rule as usd_export _attachment_filter) to an existing bundle, enabled.
import sys, numpy as np
from pxr import Usd, Sdf, UsdGeom
st = Usd.Stage.Open(sys.argv[1])
att = st.GetPrimAtPath("/root/Mechanisms/case_snap/patch")
src0 = str(att.GetRelationship("omniphysics:src0").GetTargets()[0]); src1 = str(att.GetRelationship("omniphysics:src1").GetTargets()[0])
vtx = np.asarray(att.GetAttribute("omniphysics:vtxIndicesSrc0").Get(), np.int64)
tm = UsdGeom.TetMesh(st.GetPrimAtPath(src0))
tri = np.asarray(tm.GetSurfaceFaceVertexIndicesAttr().Get(), np.int64).reshape(-1, 3)
hold = np.zeros(int(tri.max()) + 1, bool); hold[vtx[vtx < len(hold)]] = True
idx = np.nonzero(hold[tri].any(1))[0]
f = st.DefinePrim("/root/Mechanisms/case_snap/patch_filter", "OmniPhysicsElementCollisionFilter")
f.CreateRelationship("omniphysics:src0").SetTargets([Sdf.Path(src0)]); f.CreateRelationship("omniphysics:src1").SetTargets([Sdf.Path(src1)])
f.CreateAttribute("omniphysics:groupElemIndices0", Sdf.ValueTypeNames.UIntArray).Set([int(i) for i in idx])
f.CreateAttribute("omniphysics:groupElemCounts0", Sdf.ValueTypeNames.UIntArray).Set([int(len(idx))])
f.CreateAttribute("omniphysics:groupElemIndices1", Sdf.ValueTypeNames.UIntArray).Set([])
f.CreateAttribute("omniphysics:groupElemCounts1", Sdf.ValueTypeNames.UIntArray).Set([0])
f.CreateAttribute("omniphysics:filterEnabled", Sdf.ValueTypeNames.Bool).Set(True)
st.GetRootLayer().Save(); print("filtered", len(idx), "of", len(tri), src0, "vs", src1, "attached", len(vtx))

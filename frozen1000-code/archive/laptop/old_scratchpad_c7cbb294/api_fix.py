"""api_fix.py SCENE_USDA PRE_USDA : undo fixer2b's AddAppliedSchema (it wrote EXPLICIT apiSchemas lists): every root-layer
prim spec whose apiSchemas is now explicit but was not in PRE gets PRE's list-op back, or 'prepend [PhysxRigidBodyAPI]'."""
import sys, shutil
from pxr import Sdf
L = Sdf.Layer.FindOrOpen(sys.argv[1]); shutil.copy(sys.argv[2], "/tmp/f2b_apipre.usda"); P = Sdf.Layer.FindOrOpen("/tmp/f2b_apipre.usda")
n = 0
def walk(spec):
    global n
    for c in spec.nameChildren:
        if c.HasInfo("apiSchemas"):
            op = c.GetInfo("apiSchemas")
            if op.isExplicit:
                ps = P.GetPrimAtPath(c.path)
                old = ps.GetInfo("apiSchemas") if ps and ps.HasInfo("apiSchemas") else None
                if not (old and old.isExplicit):
                    c.SetInfo("apiSchemas", old if old else Sdf.TokenListOp.Create(prependedItems=["PhysxRigidBodyAPI"])); n += 1
        walk(c)
walk(L.pseudoRoot); L.Save(); print(sys.argv[1].split("/")[-3][:16], "restored", n)

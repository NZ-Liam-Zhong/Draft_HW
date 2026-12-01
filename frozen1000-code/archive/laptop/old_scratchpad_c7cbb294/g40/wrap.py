"""Write <dir>/render_wrap.usda: references only /World of scene.usda (drops the saved Kit /Render SDG graphs and /Orchestrator that break Replicator)."""
import sys, os
from pxr import Usd, UsdGeom
for d in sys.argv[1:]:
    st = Usd.Stage.Open(d + "/scene.usda")
    mpu = UsdGeom.GetStageMetersPerUnit(st); up = UsdGeom.GetStageUpAxis(st)
    open(d + "/render_wrap.usda", "w").write(f'#usda 1.0\n(\n    defaultPrim = "World"\n    metersPerUnit = {mpu}\n    upAxis = "{up}"\n)\n\ndef Xform "World" (\n    prepend references = @./scene.usda@</World>\n)\n{{\n}}\n')
    print(d, mpu, up)

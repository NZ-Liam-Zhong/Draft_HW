from pathlib import Path
import shutil
from pxr import Usd, Gf
A=Path('assets');base=A/'device_base.usda'
if not base.exists():shutil.copy2(A/'device.usda',base)
stage=Usd.Stage.Open(str(base));stage.GetRootLayer().Export(str(A/'device.usda'))
stage=Usd.Stage.Open(str(A/'device.usda'));scale=1.12
for p in stage.Traverse():
 for a in p.GetAttributes():
  name=a.GetName();val=a.Get()
  if val is None:continue
  if name=='points':a.Set([Gf.Vec3f(*[float(q)*scale for q in v]) for v in val])
  elif name in ['xformOp:translate','xformOp:scale','physics:localPos0','physics:localPos1']:
   a.Set(type(val)(*[float(q)*scale for q in val]))
  elif name in ['radius','height']:a.Set(float(val)*scale)
stage.GetRootLayer().Save()
# Surface color refinements.
for file in A.glob('*.mtl'):
 s=file.read_text().replace('Kd 0.95 0.52 0.006','Kd 0.95 0.67 0.008').replace('Kd 0.34 0.51 0.09','Kd 0.48 0.56 0.18')
 file.write_text(s)
print('device rescaled 1.12; yellow handles and bowl green refined')

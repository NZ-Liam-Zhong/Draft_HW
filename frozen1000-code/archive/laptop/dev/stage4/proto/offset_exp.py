"""Copy an export and set the bag's (and the note's) PhysX rest/contact offsets: offset_exp.py <src> <dst> <rest_m>"""
import shutil, sys
from pathlib import Path
from pxr import Usd
src, dst, rest = Path(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3])
if dst.exists():
    shutil.rmtree(dst)
shutil.copytree(src, dst)
stage = Usd.Stage.Open(str(next(dst.glob("scene.usd*"))))
for p in stage.Traverse():
    if str(p.GetPath()) == "/root/Deformables/bag":
        print(p.GetPath(), p.GetAttribute("physxCollision:restOffset").Get(), p.GetAttribute("physxCollision:contactOffset").Get())
        p.GetAttribute("physxCollision:restOffset").Set(rest)
        p.GetAttribute("physxCollision:contactOffset").Set(2 * rest + 2e-3)
stage.GetRootLayer().Save()

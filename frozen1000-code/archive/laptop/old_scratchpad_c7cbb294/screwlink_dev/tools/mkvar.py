"""mkvar.py <scene dir> : make the dev test variants of a twin (copies; the delivered twin is untouched)."""
import shutil, sys
from pathlib import Path
d = Path(sys.argv[1])
def mk(src, dst, edits):
    if (d / dst).exists():
        shutil.rmtree(d / dst)
    shutil.copytree(d / src, d / dst, ignore=shutil.ignore_patterns("__pycache__", "run"))
    p = d / dst / "scene.py"; s = p.read_text()
    for old, new in edits:
        assert s.count(old) == 1, (dst, old[:70], s.count(old)); s = s.replace(old, new)
    p.write_text(s); print("made", dst)
SCREW_A = "scene.add(rss.screw('terminal_screw_1',part='terminal_device/screw_1',into='terminal_device/housing',pitch=.0005,thread_len=.004,crack_torque=.2,break_force=5.0,state='threaded',travel=.0005))"
COLL_OLD = "physics=replace(physics,collision=rss.CollisionSpec(contact_matching='sticky'))"
COLL_NEW = "physics=replace(physics,collision=replace(physics.collision,contact_matching='sticky'))  # keep MuJoCo's contact law"
if "019fd4de" in d.name:
    J5 = "for i in range(5)))"
    # A_fx: the delivered asset (screw_1 on its revolute), rods on MuJoCo, contact law kept, the retrofit's screw
    mk("o_mj", "fx", [(COLL_OLD, COLL_NEW), (J5, "for i in (0,2,3,4)))\n" + SCREW_A)])
    # A_fxj: the same, the screw's own JointSpec left in (the library must ignore it)
    mk("o_mj", "fxj", [(COLL_OLD, COLL_NEW), (J5, "for i in range(5)))\n" + SCREW_A)])
    # A_rfx: the retrofit's hand-edited asset (joint deleted), rods on MuJoCo, contact law kept
    mk("mj", "rfx", [(COLL_OLD, COLL_NEW)])
else:
    mk("mj", "fx", [])

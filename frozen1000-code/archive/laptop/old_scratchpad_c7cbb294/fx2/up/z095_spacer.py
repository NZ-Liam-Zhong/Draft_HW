"""z095_spacer.py TWIN : spacer collider = a 4-box ring with a true 5.6 mm bore (CoACD narrowed the 5.4 mm bore to
~3.8 mm and pinched the 4.6 mm screw shank). Nut seated 0.3 mm clear of B's lap. (fixer2, 2026-11-13)"""
import sys
from pathlib import Path
T = Path(sys.argv[1]); A = T / "assets"
def box(lo, hi):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(1, 2, 4, 3), (5, 7, 8, 6), (1, 5, 6, 2), (3, 4, 8, 7), (1, 3, 7, 5), (2, 6, 8, 4)]
    return "".join("v %.5f %.5f %.5f\n" % p for p in v) + "".join("f %d %d %d %d\n" % q for q in f)
r, R, h = 0.0028, 0.0075, 0.004
bx = [((-R, -R, -h), (-r, R, h)), ((r, -R, -h), (R, R, h)), ((-r, -R, -h), (r, -r, h)), ((-r, r, -h), (r, R, h))]
for i, (lo, hi) in enumerate(bx): (A / f"spacer_ring_{i}.obj").write_text(box(lo, hi))
s = (T / "scene.py").read_text()
old = "    asset(f'seat_spacer_{i}','spacer.obj',(x,y,.752),.003,WHITE,collider='components')  # open bore (a hull sealed it)"
new = ("    asset(f'seat_spacer_{i}','spacer.obj',(x,y,.752),.003,WHITE,\n"
       "          proxies=tuple(f'assets/spacer_ring_{k}.obj' for k in range(4)))  # ring with its 5.6 mm bore open (a hull sealed it)")
assert old in s; s = s.replace(old, new)
old2 = "mated=(0., 0., -.0165, 0., 0., 0., 1.)))  # flush on B's lap: 14 mm of laps (fixer2)"
assert old2 in s; s = s.replace(old2, "mated=(0., 0., -.0168, 0., 0., 0., 1.)))  # on B's lap (0.3 mm clear): 14 mm of laps (fixer2)")
(T / "scene.py").write_text(s); print("ok")

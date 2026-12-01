import sys
p = sys.argv[1]; s = open(p).read()
old = "  x=-.87+1.74*i/48"
assert old in s
s = s.replace(old, "  x=-.835+1.705*i/48  # left hem 7 mm clear of left_wall (was -.87: 28 mm inside the wall slab; fixer2 2026-11-13)")
open(p, "w").write(s); print("ok")

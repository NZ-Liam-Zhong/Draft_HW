import sys
p=sys.argv[1]; s=open(p).read()
old="pos_tol=.003, rot_tol=1.6, release_pos_tol=.006))"
assert old in s
s=s.replace(old,"pos_tol=.003, rot_tol=3.2, release_pos_tol=.006))")
s=s.replace("# as a re-forming snap of tiny_screw onto the tip: brought with its head within 3 mm of the tip face (any tilt up to\n# ~90 deg; the magnet pulls it straight, drawn home over 0.2 s)","# as a re-forming snap of tiny_screw onto the tip: brought with its head within 3 mm of the tip face (at any tilt:\n# the magnet pulls it straight, drawn home over 0.2 s)")
open(p,"w").write(s); print("ok")

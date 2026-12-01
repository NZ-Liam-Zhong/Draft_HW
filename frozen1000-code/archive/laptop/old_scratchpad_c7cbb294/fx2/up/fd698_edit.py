import sys
p = sys.argv[1]; s = open(p).read()
anchor = """screwdriver=asset('screwdriver',at=tuple(_tool_tip),quat=tuple(_tool_q),mass=.026,
    collider='aabb',finish=Finish(roughness=.28,metallic=.85))
"""
assert anchor in s and "screwdriver_magnet" not in s
add = """# Magnetic bit (fixer2 2026-11-13): the driver's magnetized tip picks up the task screw and carries it. Modelled
# as a re-forming snap of tiny_screw onto the tip: brought with its head within 3 mm of the tip face (any tilt up to
# ~90 deg; the magnet pulls it straight, drawn home over 0.2 s) it clings coaxially, head on the tip, shank out
# along the bit (screw +z = tool +z; tool origin = tip face, screw head top at +0.4 mm). It lets go past the magnet's
# pull, 0.2 N (about 200x the 0.1 g screw's weight), e.g. when the screw is seated and the driver is drawn away.
scene.add(rss.snap('screwdriver_magnet', 'screwdriver', 'tiny_screw', break_force=.2, state='separate',
    mated=(0., 0., -.0005, 0., 0., 0., 1.), pos_tol=.003, rot_tol=1.6, release_pos_tol=.006))
"""
open(p, "w").write(s.replace(anchor, anchor + add)); print("edited")

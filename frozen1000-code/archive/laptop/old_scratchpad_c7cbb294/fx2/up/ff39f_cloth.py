import sys
p = sys.argv[1]; s = open(p).read()
old = "  x=-.835+1.705*i/48  # left hem 7 mm clear of left_wall (was -.87: 28 mm inside the wall slab; fixer2 2026-11-13)"
assert old in s; s = s.replace(old, "  x=-.87+1.74*i/48")
old2 = "_soft=rss.backend('vbd',rigid_body_contact_buffer_size=1024)"
assert old2 in s
s = s.replace(old2, "# Cloth on VBD at 2 substeps (1 kHz, as the scene's original GENERIC preset ran it): at 500 Hz the hung curtain did\n# not hold its shape in the export settle and then moved 152 mm at rest in Isaac (fixer2 2026-11-13).\n_soft=rss.backend('vbd',substeps=2,rigid_body_contact_buffer_size=1024)")
open(p, "w").write(s); print("ok")

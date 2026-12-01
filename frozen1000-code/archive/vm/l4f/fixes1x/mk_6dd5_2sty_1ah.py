import sys;p=sys.argv[1];s=open(p).read()
old="    cx, cy, z = -.065, -.565, .018 + i*.033\n"
assert s.count(old)==1
s=s.replace(old,"""    # fixer1ah 2026-11-14: the authored 7-high stack (z .018 + i*.033) is not at rest in RoboSimStudio: it slides during the
    # whole-scene construction settle (in the original export payload_07 had already slid 24 cm to y -.33), and how far it gets
    # depends on everything else in the settle (twin305: payloads 06/07 exported mid-slide, thrown 528-593 mm in Isaac).
    # Two short stacks (4 + 3) one behind the other at the original x (centred on the cover; a stack near the cover edge dragged the cloth and the cartons on it); same parcels, payloads, materials and pitch.
    cx, cy, z = -.065, (-.565 if i < 4 else -.30), .018 + (i if i < 4 else i - 4)*.033
""")
open(p,"w").write(s); print("ok")

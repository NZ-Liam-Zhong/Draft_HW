import sys;p=sys.argv[1];s=open(p).read()
old="    cx, cy, z = -.065, -.565, .018 + i*.033\n"
assert s.count(old)==1
s=s.replace(old,"""    # fixer1ah 2026-11-14: the authored 7-high stack (z .018 + i*.033) is not at rest in RoboSimStudio: the filled_mailer
    # shells (33 mm as built) flatten to ~17 mm under the parcels above and the upper layers slide during the whole-scene
    # construction settle (original export: payload_07 had already slid 24 cm to y -.33); how far it gets depends on the rest of
    # the settle (twin305: payloads 06/07 exported mid-slide, thrown 528-593 mm in Isaac; a 4-high stack still slid 72 mm).
    # Three short stacks (3 + 2 + 2) one behind the other at the original x, centred on the cover; same parcels, payloads,
    # materials and pitch.
    _k, _j = ((i, 0) if i < 3 else (i - 3, 1) if i < 5 else (i - 5, 2))
    cx, cy, z = -.065, (-.565, -.31, -.055)[_j], .018 + _k*.033
""")
open(p,"w").write(s); print("ok")

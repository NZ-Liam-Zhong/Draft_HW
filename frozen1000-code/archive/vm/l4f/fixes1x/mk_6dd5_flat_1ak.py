# fixer1ak 2026-11-14 (coordinator decision 1, option (a)): re-author the BACKGROUND pre-packed parcel stack so it is at rest
# when built. usage: mk_6dd5_flat_1ak.py TWINDIR H PITCH Z0   (patches TWINDIR/scene.py + TWINDIR/mailer_geometry.py in place)
#   H     half-thickness of the filled_mailer profile (layer offset from the mid-plane) [m]; source build .0125 (33 mm shells)
#   PITCH stack pitch [m]; source .033
#   Z0    centre height of the lowest parcel/payload above the bench [m]; source .018
# Task mailers (mailer_01..07, 305 mm), cartons, cover, task.json: unchanged.
import sys
d, H, P, Z0 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
p = d + "/scene.py"; s = open(p).read()
old = "    cx, cy, z = -.065, -.565, .018 + i*.033\n"
assert s.count(old) == 1
s = s.replace(old, f"""    # fixer1ak 2026-11-14 (coordinator decision, option (a)): the authored 7-high stack (z .018 + i*.033, 33 mm
    # filled_mailer shells) is not at rest in RoboSimStudio: the shells flatten to ~15-17 mm under the parcels above and
    # the upper layers slide during the construction settle. Re-authored at rest: flatter filled_mailer profile
    # (mailer_geometry.H = {H}) at a pitch near the settled thickness. Same parcels, payloads, footprint, materials.
    cx, cy, z = -.065, -.565, {Z0} + i*{P}
""")
open(p, "w").write(s)
g = d + "/mailer_geometry.py"; s = open(g).read()
assert s.count(".0125") == 3
s = s.replace("from robosimstudio_materials.bag import EntityBagSuperdex\n",
              "from robosimstudio_materials.bag import EntityBagSuperdex\n\n"
              f"# fixer1ak 2026-11-14: profile half-thickness (source build .0125 = 33 mm shells that flattened to ~15-17 mm\n"
              f"# under the stack in RSS and Isaac); flatter so the background stack is built at rest.\nH = {H}\n")
s = s.replace(".0125", "H")
open(g, "w").write(s); print("ok", d, H, P, Z0)

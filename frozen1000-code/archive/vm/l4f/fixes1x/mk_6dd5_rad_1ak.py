# fixer1ak TRIAL (not approved yet): background packed_film contact radius (particle_radius) for existing_parcel_* only.
# usage: mk_6dd5_rad_1ak.py TWINDIR R   (run after mk_6dd5_flat_1ak.py)
import sys
d, R = sys.argv[1], float(sys.argv[2]); p = d + "/scene.py"; s = open(p).read()
old = "packed_film = replace(film, thickness=.001, shell_young=2.e8)\n"
assert s.count(old) == 1
s = s.replace(old, f"""# fixer1ak 2026-11-14 TRIAL: contact skin of the background parcels {R} m (source: the task film's .004). With a 4 mm skin
# a collision-free 7-high stack needs a 33 mm pitch (payload 15 mm + 2 x 4 mm skin inside + 8 mm between parcels); under
# load it flattens to the 15 mm payload pitch (films squeezed through) and slides. A thinner skin lets it be built near rest.
packed_film = replace(film, thickness=.001, shell_young=2.e8, particle_radius={R})
""")
open(p, "w").write(s); print("ok", d, R)

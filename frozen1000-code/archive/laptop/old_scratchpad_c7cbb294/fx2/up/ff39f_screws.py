import json, sys
probe, scene = sys.argv[1], sys.argv[2]
d = json.load(open(probe))["final"]
rows = []
for i in range(15):
    k = "/root/Objects/loose_screw_%02d" % (i + 1); p = d[k]
    rows.append(" (%.4f,%.4f,%.4f,(%.5f,%.5f,%.5f,%.5f))," % (p[0], p[1], p[2] - 0.74 + 0.0002, p[3], p[4], p[5], p[6]))
s = open(scene).read()
old = """rng=np.random.default_rng(23)
for i in range(15):
 x=.265+rng.uniform(-.035,.055);y=.115+rng.uniform(-.045,.062)
 a=float(rng.uniform(-math.pi,math.pi))
 q=(math.cos(a/2)/math.sqrt(2),math.sin(a/2)/math.sqrt(2),math.sin(a/2)/math.sqrt(2),math.cos(a/2)/math.sqrt(2))
 meshbody('loose_screw_%02d'%(i+1),sv,(x,y,.004),mass=.0015,quat=q)"""
assert old in s
new = ("# Each lies where it comes to rest (Isaac settle of the scattered layout, fixer2 2026-11-13): laid at random\n"
       "# yaws on their sides they rocked/rolled up to 23 mm in Isaac. Same 15 screws, same scatter (moved <= 9 mm).\n"
       "LOOSE_SCREWS=(\n" + "\n".join(rows) + "\n)\n"
       "for i,(x,y,z,q) in enumerate(LOOSE_SCREWS):\n meshbody('loose_screw_%02d'%(i+1),sv,(x,y,z),mass=.0015,quat=q)")
open(scene, "w").write(s.replace(old, new)); print("ok")

import sys
p, orig = sys.argv[1], sys.argv[2]
s = open(p).read(); o = open(orig).read()
i = s.index("# Each lies where it comes to rest"); j = s.index("meshbody('loose_screw_%02d'%(i+1),sv,(x,y,z),mass=.0015,quat=q)") + len("meshbody('loose_screw_%02d'%(i+1),sv,(x,y,z),mass=.0015,quat=q)")
old_block = """rng=np.random.default_rng(23)
for i in range(15):
 x=.265+rng.uniform(-.035,.055);y=.115+rng.uniform(-.045,.062)
 a=float(rng.uniform(-math.pi,math.pi))
 q=(math.cos(a/2)/math.sqrt(2),math.sin(a/2)/math.sqrt(2),math.sin(a/2)/math.sqrt(2),math.cos(a/2)/math.sqrt(2))
"""
assert old_block in o
new_block = old_block + """ # Distractors (never operated) collide as their box (fixer2 2026-11-13): on the screw's round head/shank mesh a
 # loose screw lying on its side rocks and rolls in circles with nothing to stop it (no rolling resistance in
 # PhysX or MuJoCo): up to 23 mm at rest in Isaac. The task's service screws keep their mesh colliders.
 scene.add(rss.body(name='loose_screw_%02d'%(i+1),entity='native_proxy_rigid',asset=AssetSpec(path=sv[0],material_colors=True),
  collider='aabb',at=to_work((x,y,.004)),quat=q,mass=.0015,friction=.8,finish=F,contact_gap=.0002))"""
s = s[:i] + new_block + s[j:]
open(p, "w").write(s); print("ok")

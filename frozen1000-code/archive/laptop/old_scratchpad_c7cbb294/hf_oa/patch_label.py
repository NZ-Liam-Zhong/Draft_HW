import sys
p = sys.argv[1]; s = open(p).read()
old = """label=scene.add(rss.tape(name='label',size=(.027,.041),cells=(4,7),at=(-.17,-.25,.0018),
    on='',tab=0.,settle_frames=0,color=(.94,.94,.86),"""
new = """# Contact radius 0.7 mm (was the default 0.5 mm, exactly Isaac's soft rest offset, so Isaac never moved the label).
label=scene.add(rss.tape(name='label',size=(.027,.041),cells=(4,7),at=(-.17,-.25,.0018),
    on='',tab=0.,settle_frames=0,color=(.94,.94,.86),material=replace(PAPER_LABEL,particle_radius=.0007),"""
assert s.count(old) == 1
s = s.replace(old, new)
s = s.replace("from robosimstudio_materials.paper import PAPER\n", "from robosimstudio_materials.paper import PAPER\nfrom robosimstudio_materials.tape import PAPER_LABEL\n", 1)
open(p, "w").write(s)

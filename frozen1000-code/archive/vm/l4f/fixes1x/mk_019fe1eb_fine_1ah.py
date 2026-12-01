import sys;p=sys.argv[1];s=open(p).read()
a="def pouch(name,x,y,z=.004,angle=0,size=(.16,.085),color=(.72,.76,.96),printed=True):"
b="    ref=scene.add(rss.bag(name=name,size=size,cells=(12,8),at=(x,y,z),quat=q,"
c="blue_pouch = pouch('blue_pouch',.052,.055,angle=-math.pi/2)"
for t in (a,b,c): assert s.count(t)==1, t
s=s.replace(a,"def pouch(name,x,y,z=.004,angle=0,size=(.16,.085),color=(.72,.76,.96),printed=True,cells=(12,8)):")
s=s.replace(b,"    ref=scene.add(rss.bag(name=name,size=size,cells=cells,at=(x,y,z),quat=q,")
s=s.replace(c,"""# fixer1ah (coordinator-approved 2026-11-14, resolution increase only): the task pouch's film is meshed at (24,16) cells
# (6.7 x 5.3 mm) instead of (12,8) (13.3 x 10.6 mm). At 12x8 the film particles are farther apart than the 12 mm wide nail
# files are wide, so the film settles between particles around a file (L1: both files end above all pouch film). Same size,
# material, lip, seal and settle; the other pouches are unchanged.
blue_pouch = pouch('blue_pouch',.052,.055,angle=-math.pi/2,cells=(24,16))""")
open(p,"w").write(s); print("ok")

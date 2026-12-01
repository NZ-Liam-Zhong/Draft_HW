import robosimstudio as rss, sys
phys = getattr(rss, sys.argv[1])
s = rss.Scene(cell="void", physics=phys)
s.add(rss.box(name="a", at=(0,0,0.025)))
s.add(rss.box(name="b", at=(0,0,0.075)))
s.add(rss.join("g", "a", "b"))
try:
    sim = s.build(); print("BUILT", sim.mechanisms, sim.scene.program.summary())
except Exception as e:
    print("ERR", type(e).__name__, e)

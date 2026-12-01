"""A seal under rss.BAG_60HZ (GENERIC + bag on SuperDex): builds, holds closed 1 s, set_state opens and closes it."""
import robosimstudio as rss

scene = rss.Scene(cell="void", physics=rss.BAG_60HZ)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.3, 0.3, 0.02)))
scene.add(rss.bag(name="bag", size=(0.16, 0.12), cells=(16, 12), at=(0.0, 0.0, 0.005), settle_frames=30))
scene.add(rss.box(name="cube", half=(0.02, 0.02, 0.02), at=(0.15, 0.0, 0.02), mass=0.1))
scene.add(rss.seal("zip", "bag", break_force=2.0))
sim = scene.build()
m = sim.mechanisms["zip"]
sim.run(60)
print("BAG_60HZ rest:", m.state, [round(p.force, 4) for p in m.points])
sim.mechanisms.set_state("zip", "open")
sim.run(10)
sim.mechanisms.set_state("zip", "closed")
sim.run(30)
print("after set_state open/closed:", m.state, [round(p.force, 4) for p in m.points], [e[1:] for e in m.events])

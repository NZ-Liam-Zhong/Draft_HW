# A label lying on the table away from a phone, an adhesive that is live (rss.stick restick=True), built peeled.
import robosimstudio as rss

scene = rss.Scene(cell="void", physics=rss.SEAL_500HZ)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.35, 0.3, 0.02)))
scene.add(rss.box(name="phone", half=(0.04, 0.07, 0.005), at=(0.05, 0.0, 0.005), mass=0.15))
scene.add(rss.sheet(name="label", size=(0.04, 0.02), cells=(8, 4), at=(-0.15, 0.0, 0.0025)))
scene.add(rss.stick("label_glue", "label", "phone", break_force=0.05, state="peeled", restick=True))

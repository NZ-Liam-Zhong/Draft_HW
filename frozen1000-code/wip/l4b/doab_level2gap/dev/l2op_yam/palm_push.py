p, q = world.pose("product_box_05"); lo, hi = world.bbox("product_box_05")
g.open(); g.move_to((p[0], p[1], hi[2] + 0.12), speed=0.4)
log("clear above:", world.palm_clear(g))
g.move_to((p[0], p[1], hi[2] - 0.05 - 0.01), speed=0.05)   # palm bottom (TCP+0.045) 15 mm into the box top
log("clear when pressed:", world.palm_clear(g), g.palm_contacts())

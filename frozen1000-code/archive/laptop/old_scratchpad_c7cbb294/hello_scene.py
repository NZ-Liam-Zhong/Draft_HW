import robosimstudio as rss
scene = rss.Scene(cell="bench_075", name="hello")
scene.add(rss.box(name="cube", half=(0.025,)*3, at=(0,0,0.2)))
scene.add(rss.robot("panda"))

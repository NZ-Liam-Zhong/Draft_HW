"""mkz140.py: z140 hand-fix variants on E (/home/rss/rss/dev/cable/z140/<V>/twin) from the delivered twin (orig/).
H1: rack_cable both ends anchored + tan_bag weightless in the model after its fixture constraints are made (the
    exporter pins weightless nodes, as for the curtain); monitor_cable unchanged.
H2: H1 + monitor_cable routed straight down its installed line (same two end points), both ends anchored.
H3: H1 + monitor_cable straight, anchored at its top end only (hangs from it)."""
import shutil
from pathlib import Path

D = Path("/home/rss/rss/dev/cable")
SRC = D / "orig" / "holoassist__z140-aug-16-22-gladom_disassemble" / "twin"
RACK = ('scene.add(rss.RodSpec(name="rack_cable",entity="gladom_room_cable",nodes=rack_nodes,radius=.0022,',
        'scene.add(rss.RodSpec(name="rack_cable",entity="gladom_room_cable",nodes=rack_nodes,radius=.0022,anchors=("start","end"),')
MON_ROUTE = ("    nodes.append((-1.28+.035*math.sin(math.pi*t),2.70-.09*math.sin(math.pi*t),1.40-1.24*t-.75))",
             "    nodes.append((-1.28,2.70,1.40-1.24*t-.75))  # straight down its installed line: at rest as built")
MON_ANCH = ('nodes=tuple(nodes),radius=.0028,anchors=("start","end"),', 'nodes=tuple(nodes),radius=.0028,anchors=("start",),')
BAG_OLD = "        super().on_scene_ready(pipeline)\n\n\nfrom robosimstudio_materials.rod.superdex"
BAG_NEW = ("        super().on_scene_ready(pipeline)\n"
           "        # A room fixture in Isaac too: its nodes are weightless in the model (after SuperDex took its masses),\n"
           "        # so the exporter pins them where they are, as it does the curtain's.\n"
           "        m=pipeline.model.particle_mass.numpy(); m[self.particles]=0.0; pipeline.model.particle_mass.assign(m)\n"
           "\n\nfrom robosimstudio_materials.rod.superdex")
V = {"H1": [RACK], "H2": [RACK, MON_ROUTE], "H3": [RACK, MON_ROUTE, MON_ANCH]}
for v, edits in V.items():
    dst = D / "z140" / v / "twin"
    if dst.exists(): shutil.rmtree(dst)
    shutil.copytree(SRC, dst, ignore=shutil.ignore_patterns("run", "__pycache__"))
    p = dst / "scene.py"; s = p.read_text()
    for a, b in edits:
        assert s.count(a) == 1, (v, a[:50]); s = s.replace(a, b)
    p.write_text(s)
    c = dst / "components.py"; s = c.read_text()
    assert s.count(BAG_OLD) == 1, "bag hook"; c.write_text(s.replace(BAG_OLD, BAG_NEW))
    print("made", dst)

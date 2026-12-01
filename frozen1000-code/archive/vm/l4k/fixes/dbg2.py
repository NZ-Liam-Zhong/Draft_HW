import sys, os
sys.path.insert(0, os.path.expanduser("~/rss/fixes/_exporter/pkg")); sys.path.insert(1, os.path.expanduser("~/rss/rss_real2sim_pipeline"))
import robosimstudio.scene.mechanisms as M
orig = M._static_frame_compose
def spy(entities, part, rel):
    name = str(part).partition("/")[0]
    ent = next((e for e in entities if getattr(e, "name", None) == name), None)
    print("SPY", part, "ent", type(ent).__name__ if ent else None, "spec", type(getattr(ent, "spec", None)).__name__,
          "xform", getattr(getattr(ent, "spec", None), "xform", "MISSING"), [a for a in dir(ent) if not a.startswith("__")][:30] if ent else None)
    out = orig(entities, part, rel); print("SPY out", out); return out
M._static_frame_compose = spy
twin = sys.argv[1]; sys.path.insert(0, twin); os.chdir(twin)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
sim = run_scene_file(twin + "/scene.py")
for m in sim.scene.mechanisms:
    if "toner" in m.spec.name: print("MECH", m.spec.name, m.body_a, m.body_b, [round(float(v), 4) for v in m.rel_pose])

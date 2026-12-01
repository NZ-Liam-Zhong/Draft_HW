import sys, os
sys.path.insert(0, os.path.expanduser("~/rss/fixes/_exporter/pkg"))
import robosimstudio, robosimstudio.scene.mechanisms as M
print("lib", robosimstudio.__file__, "patched", hasattr(M, "_static_frame_compose"))
twin = sys.argv[1]; sys.path.insert(0, twin); os.chdir(twin)
import runpy
g = runpy.run_path(twin + "/scene.py", run_name="twin_scene")
scene = g["scene"]
for sp in getattr(scene, "specs", []) or []:
    pass
names = [n for n in ("toner_bay", "black_socket", "black_toner_socket") ]
for attr in ("entities", "specs", "items", "statics"):
    v = getattr(scene, attr, None)
    if v is not None: print("scene has", attr, type(v))
for e in (getattr(scene, "specs", None) or getattr(scene, "items", None) or []):
    if getattr(e, "name", "") in names: print("spec", type(e).__name__, getattr(e, "xform", None), getattr(e, "entity", None))

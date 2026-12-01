import sys, json
from pathlib import Path
tk = sys.argv[1]; sys.path.insert(0, tk)
import level1
app = level1.start_app()
import doab_eval as de
W = Path("/home/test/rss/robosimstudio/examples/live/twins"); sid = sys.argv[2]
b, t = W / f"{sid}__isaac", W / f"{sid}__level1"
man = json.loads((b / "manifest.json").read_text()); st = level1.open_stage(b / man["stage"], use_context=False)
info = de.load_twin_info(t, bundle=b)
sc = de.Scene(b, t, st, twin_info=info, physx=None, manifest=man)
for n in sys.argv[3:]:
    try: print("NAMEDBG", tk.split("/")[-1], n, sc.parts_of(n)[:3], sc._kind.get(n))
    except Exception as e: print("NAMEDBG", tk.split("/")[-1], n, "ERR", e)
print("NAMEDBG aliases", {k: v for k, v in (info.get("aliases") or {}).items() if "carton" in k or "latch" in k or any("carton" in x or "latch" in x for x in v)})
print("NAMEDBG pose_map", {k: v for k, v in (info.get("pose_map") or {}).items() if "carton" in k or "latch" in k})
app.close()

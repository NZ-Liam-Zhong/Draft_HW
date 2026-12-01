import sys, json, shutil, tempfile
from pathlib import Path
tk = sys.argv[1]; sys.path.insert(0, tk)
import level1
app = level1.start_app()
import doab_eval as de
C = Path(sys.argv[2]); sid = C.name
b = C / f"{sid}__isaac"
for mode in ("cached", "retry"):
    t = Path(tempfile.mkdtemp()) / "twin"; shutil.copytree(C / f"{sid}__level1", t)
    if mode == "cached":
        p = t / "twin_info.json"; d = json.loads(p.read_text()); d["pose_map_retried"] = True; p.write_text(json.dumps(d))
    info = de.load_twin_info(t, bundle=b)
    man = json.loads((b / "manifest.json").read_text()); st = level1.open_stage(b / man["stage"], use_context=False)
    sc = de.Scene(b, t, st, twin_info=info, physx=None, manifest=man)
    for n in sys.argv[3:]:
        try: print("NAMEDBG2", mode, n, sc.parts_of(n)[:2], sc._kind.get(n), "pose_map", len(info.get("pose_map") or {}), str(info.get("pose_map_error"))[:40])
        except Exception as e: print("NAMEDBG2", mode, n, "ERR", str(e)[:100])
app.close()

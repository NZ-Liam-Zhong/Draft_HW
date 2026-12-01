"""import_repairs.py <D result name>... : copy D's failed scenes into C's repair lane (2026-11-06).
D's result folder, its twin and its source clip are copied (shared AutoDL disk, a local copy) under the Gemini name
<scene>__gemini, with the status rewritten so the runner's --retry-failed ladder takes it (an earlier ladder on D is
kept as d_attempts). Prints what it imported."""
import json, shutil, sys
from pathlib import Path
D = Path("/autodl-fs/data/rss/hosts/D"); DT = Path("/autodl-fs/data/rss/shared/robosimstudio/examples/live/twins")
R = Path("/home/rss/gem_rep"); RT = Path("/opt/rss/r2/robosimstudio/examples/live/twins")
for name in sys.argv[1:]:
    sid = name.rsplit("__", 1)[0]; g = f"{sid}__gemini"
    if (R / "results" / g).exists():
        print("already imported", g); continue
    shutil.copytree(D / "results" / name, R / "results" / g, ignore=shutil.ignore_patterns("isaac"))
    if (RT / g).exists(): shutil.rmtree(RT / g)
    shutil.copytree(DT / name, RT / g, symlinks=True, ignore=shutil.ignore_patterns("*.sock", "*.pid", "__pycache__"))
    if not (R / "sources" / sid).exists():
        shutil.copytree(D / "sources" / sid, R / "sources" / sid)
    st = R / "results" / g / "status.json"; s = json.loads(st.read_text())
    s["d_attempts"] = s.pop("attempts", None); s.pop("kept_attempt", None)
    s.update(agent="gemini", imported_from_d=name)
    i = s.get("isaac") or {}
    if i.get("isaac_check_ok") is not False and i.get("grain_check_ok") is not False:
        i["isaac_check_ok"] = False; s["isaac"] = i  # never exported or no report: the ladder re-exports it first
    st.write_text(json.dumps(s, indent=2, ensure_ascii=False))
    print("imported", g)

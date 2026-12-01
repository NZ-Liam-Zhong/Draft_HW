"""One-off (2026-11-13): set objects[*].kind = "film" in authored facts for bags/sheets exported in the manifest's
cloth table (scene_facts.py missed it). Usage: python3 fix_kinds.py FACTS_DIR_ROOT  (reads plan-cache manifests)"""
import glob, json, os, sys
from pathlib import Path
root = Path(sys.argv[1]); cache = Path.home() / "rss/doab_level2op/_plan_cache"
fixed = {}
for f in glob.glob(str(root / "*/graph/facts.json")):
    sid = Path(f).parent.parent.name
    mf = cache / sid / "isaac/manifest.json"
    if not mf.exists():
        continue
    man = json.loads(mf.read_text())
    cloth = man.get("cloth") or {}
    names = {k.rsplit("/", 1)[-1] for k in (cloth if isinstance(cloth, dict) else {})}
    fa = json.loads(Path(f).read_text())
    ch = [n for n, o in fa.get("objects", {}).items() if o.get("kind") == "rigid" and n in names]
    if ch:
        for n in ch:
            fa["objects"][n]["kind"] = "film"
        fa["deformables"] = sorted(set(fa.get("deformables") or []) | set(ch))
        Path(f).write_text(json.dumps(fa, indent=1))
        fixed[sid] = ch
print(json.dumps(fixed))

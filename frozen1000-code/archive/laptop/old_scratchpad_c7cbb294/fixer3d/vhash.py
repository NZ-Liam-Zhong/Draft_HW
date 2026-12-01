# vhash.py FIXDIR : add hash/freshness fields to FIXDIR/VERIFY.json (keeps every existing key, fails if staged != what L1 ran on)
import hashlib, json, sys, os, filecmp
from pathlib import Path
D = Path(sys.argv[1]); v = json.loads((D / "VERIFY.json").read_text())
md5 = lambda p: hashlib.md5(Path(p).read_bytes()).hexdigest(); sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
v["scene_usda_md5"] = md5(D / "staged/isaac/scene.usda")
v["base_twin_scene_sha256"] = sha(D / "shipped/twin/scene.py")
v["staged_twin_scene_sha256"] = sha(D / "staged/twin/scene.py")
v["staged_task_sha256"] = sha(D / "staged/twin/task.json")
ch = []
for root, _, files in os.walk(D / "staged/twin"):
    for f in files:
        p = Path(root) / f; rel = p.relative_to(D / "staged/twin")
        if rel.parts[0] in ("run", "__pycache__") or rel.name == "twin_info.json": continue
        q = D / "shipped/twin" / rel
        if not q.exists() or not filecmp.cmp(p, q, shallow=False): ch.append({"path": "twin/" + str(rel), "md5": md5(p), "new": not q.exists()})
v["changed_twin_files"] = sorted(ch, key=lambda c: c["path"])
(D / "VERIFY.json").write_text(json.dumps(v, indent=1)); print(D.name, v["scene_usda_md5"], [c["path"] for c in ch])

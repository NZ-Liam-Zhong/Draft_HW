import json, shutil, sys
from pathlib import Path
F = Path.home() / "rss/m34/briefs.json"; shutil.copy(F, str(F) + ".bak_fixer2_rice_bag")
b = json.loads(F.read_text()); new = json.load(open(sys.argv[1]))
for k, v in new.items():
    if k in b: print("exists", k); continue
    v["added_by"] = "fixer2 E-triage route c 2026-11-13"; b[k] = v
F.write_text(json.dumps(b, indent=1, ensure_ascii=False)); print("briefs", len(b))

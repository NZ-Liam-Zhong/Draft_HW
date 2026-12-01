"""bag_family.py <twin dir>: prints "yes" when the task checks a seal state or a containment INTO a bag
(rss.bag / rss.seal names authored in scene.py, f-string {i} parts as wildcards), else "no"."""
import json, re, sys
from pathlib import Path
t = Path(sys.argv[1])
src = "".join(p.read_text(errors="ignore") for p in t.glob("*.py"))
def names(fn):
    out = []
    for m in re.finditer(fn + r"\(\s*(?:name\s*=\s*)?f?(['\"])(.+?)\1", src):
        out.append(re.compile("^" + re.sub(r"\\\{[^}]*\\\}", ".+", re.escape(m.group(2))) + "$"))
    return out
bags, seals = names(r"rss\.bag"), names(r"rss\.seal")
try:
    checks = (json.loads((t / "task.json").read_text()).get("success") or {}).get("checks") or []
except Exception:
    checks = []
hit = False
for c in checks:
    a = c.get("args") or {}
    if c.get("measure") == "mechanism_state" and isinstance(a.get("a"), str) and any(p.match(a["a"]) for p in seals):
        hit = True
    if c.get("measure") == "containment" and isinstance(a.get("b"), str) and any(p.match(a["b"]) for p in bags):
        hit = True
print("yes" if hit else "no")

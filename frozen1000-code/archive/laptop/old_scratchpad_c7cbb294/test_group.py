import sys, glob, os, collections
sys.path.insert(0, os.path.expanduser("~/rss/trial"))
import retry_new as r
from pathlib import Path
A = Path(os.path.expanduser("~/rss/attempts/openaoe__raw_019fe3dc-0446-4540-9836-18da81c19364_seg_7__codex"))
for k in ("0", "1"):
    v = r.classify(A / k / "isaac"); print(k, v["class"], v["group"], "|", v["why"])
print("---- report (attempt 1) ----"); print(r.failure_report(A / "1" / "isaac"))
c = collections.Counter(); groups = []
for d in glob.glob(os.path.expanduser("~/rss/results/*/isaac")):
    v = r.classify(Path(d)); c[v["class"]] += 1
    if v.get("group"): groups.append((d.split("/")[-2][:55], v["why"][:90]))
print(dict(c)); print("group-settling scenes:"); [print("  ", g) for g in groups]

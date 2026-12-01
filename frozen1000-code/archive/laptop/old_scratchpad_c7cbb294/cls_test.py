import json, sys
from pathlib import Path
from collections import Counter
sys.path.insert(0, str(Path("~/rss/rss_real2sim_pipeline/runner").expanduser()))
import retry
c = Counter()
for st in sorted(Path("~/rss/results").expanduser().glob("*/status.json")):
    s = json.loads(st.read_text()); i = s.get("isaac") or {}
    if i.get("isaac_check_ok") is False or i.get("grain_check_ok") is False:
        v = retry.classify(st.parent / "isaac"); c[v["class"]] += 1
        print("%-10s %-46s %s" % (v["class"], st.parent.name[:46], v["why"][:80]))
print(c)
print("--- trials")
for n in ["caryx__EM1-1444__codex", "openaoe__raw_150782_seg_7__codex",
          "openaoe__raw_019fd53a-7188-42a5-b58d-d98a5f08594b_seg_1__t0201__codex",
          "openaoe__raw_019fe40e-f6bc-41dc-830d-84f56ae15770_seg_2__codex"]:
    v = retry.classify(Path("~/rss/trial").expanduser() / n); print(v["class"], n[:40], v["why"])
print(retry.failure_report(Path("~/rss/trial/openaoe__raw_150782_seg_7__codex").expanduser()))

"""cmp_check.py <old isaac_check.json> <new isaac_check.json> <name>: one line, old -> new."""
import json
import sys

a, b = (json.load(open(p)) for p in sys.argv[1:3])
w = (b.get("worst_drift") or [{}])[0]
print(sys.argv[3][:44], a.get("tolerance", a.get("ok")), "->", b.get("tolerance"), "finite", b.get("finite"),
      "drift %.3f->%.3f" % (a.get("max_rest_drift_m") or 0, b.get("max_rest_drift_m") or 0),
      "rope %.3f->%.3f" % (a.get("max_rope_drift_m") or 0, b.get("max_rope_drift_m") or 0),
      w.get("body", "").split("/")[-1], b.get("error") or "", flush=True)

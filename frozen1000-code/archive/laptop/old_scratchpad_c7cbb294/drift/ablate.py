#!/usr/bin/env python3
"""ablate.py <cfgdir> <feature>...: edit the PRIVATE exporter copy in <cfgdir>/pp to switch off pre-backup workarounds."""
import sys
from pathlib import Path

C = Path(sys.argv[1])
p = C / "pp/rss_isaac_export/usd_export.py"
s = p.read_text()
EDITS = {
    "screwfilter": ("        if host is not None:\n            UsdPhysics.FilteredPairsAPI.Apply(bprim)",
                    "        if False and host is not None:\n            UsdPhysics.FilteredPairsAPI.Apply(bprim)"),
    "screwlight": ("SCREW_LIGHT_INERTIA = 1e-7\n", "SCREW_LIGHT_INERTIA = 0.0\n"),
    "breakscale": ("        self._articulation_break_limits()\n", "        pass  # ablated: _articulation_break_limits\n"),
}
for f in sys.argv[2:]:
    old, new = EDITS[f]
    assert s.count(old) == 1, (f, s.count(old))
    s = s.replace(old, new)
p.write_text(s)
(C / "VERSIONS").write_text((C / "VERSIONS").read_text().strip() + " ablated=" + ",".join(sys.argv[2:]) + "\n")
print("ok", C.name, sys.argv[2:])

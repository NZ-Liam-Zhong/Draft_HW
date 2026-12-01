import sys, types
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
c = {"measure": "containment", "args": {"a": "x", "b": "y"}, "op": ">=", "value": 0.95, "hold_s": 1.0}
h = de.HoldTracker([c])
for t, v in [(0.0, 1.0), (0.5, 0.5), (1.0, 1.0)]:
    h.add(t, [{"value": v, "pass": v >= 0.95, "detail": {}}])
r = h.verdict()[0]
print("HOLDTEST value agrees with pass (dip in window)", "PASS" if (r["pass"] is False and r["value"] == 0.5 and r["final_value"] == 1.0) else f"FAIL {r}")
h2 = de.HoldTracker([c])
for t, v in [(0.0, 1.0), (0.5, 0.97), (1.0, 1.0)]:
    h2.add(t, [{"value": v, "pass": v >= 0.95, "detail": {}}])
r2 = h2.verdict()[0]
print("HOLDTEST holding window reports its worst passing value", "PASS" if (r2["pass"] is True and r2["value"] == 0.97) else f"FAIL {r2}")
c3 = {"measure": "mechanism_state", "args": {"a": "m"}, "op": "==", "value": "snapped", "hold_s": 1.0}
h3 = de.HoldTracker([c3])
for t, v in [(0.0, "snapped"), (0.5, "separate"), (1.0, "snapped")]:
    h3.add(t, [{"value": v, "pass": v == "snapped", "detail": {}}])
r3 = h3.verdict()[0]
print("HOLDTEST state check reports the failing state", "PASS" if (r3["pass"] is False and r3["value"] == "separate") else f"FAIL {r3}")

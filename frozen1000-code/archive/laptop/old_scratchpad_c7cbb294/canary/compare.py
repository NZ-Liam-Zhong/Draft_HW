"""compare.py <labelA> <labelB>: what changed between two canary runs (e.g. Isaac 6.2 vs a new version)."""
import json, sys
S = "/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/canary/"
A, B = ({json.loads(l)["scene"]: json.loads(l) for l in open(S + x + ".jsonl") if l.strip()} for x in sys.argv[1:3])
mm = lambda v: "-" if v is None else f"{v*1000:.1f}"
changed = 0
for s in A:
    a, b = A[s], B.get(s, {})
    diffs = []
    if a.get("tolerance") != b.get("tolerance"): diffs.append(f"result {a.get('tolerance')} -> {b.get('tolerance')}")
    for k in ("max_rest_drift_m", "max_soft_motion_m", "max_soft_drop_m"):
        x, y = a.get(k) or 0, b.get(k) or 0
        if abs(x - y) > max(0.002, 0.25 * max(x, y)): diffs.append(f"{k[:-2]} {mm(x)} -> {mm(y)} mm")
    for k in ("mechanisms_failed", "joint_breaks", "rigid_bodies", "soft_pieces", "finite"):
        if a.get(k) != b.get(k): diffs.append(f"{k} {a.get(k)} -> {b.get(k)}")
    if diffs: changed += 1; print(f"{s[:60]:60} " + "; ".join(diffs))
print(f"{changed} of {len(A)} canary scenes changed")
va = next(iter(A.values())).get("versions_check"); vb = next(iter(B.values()), {}).get("versions_check")
print("versions:", va, "->", vb)

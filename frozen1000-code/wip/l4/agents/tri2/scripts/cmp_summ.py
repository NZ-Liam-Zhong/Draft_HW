"""cmp_summ.py <sid...>: base vs new (selfCollision) per scene: export, rest check, L1."""
import json, sys, os
R = os.path.expanduser("~/rss/agents/tri2/runs")
def J(p):
    try: return json.load(open(p))
    except Exception: return None
def rest(r):
    if not r: return "-"
    d = r.get("deformables") or []
    return (f"{'ok' if r.get('ok') else 'FAIL'} rig>{r.get('n_bodies_over_rest_tol')} drift{1000*(r.get('max_rest_drift_m') or 0):.1f}mm "
            f"softpk{1000*max([x.get('peak_point_motion_m') or 0 for x in d] or [0]):.1f}mm")
def l1(r):
    if not r: return "-"
    c = r.get("checks") or []
    return f"{'PASS' if r.get('pass') else 'fail'} {sum(1 for x in c if x.get('pass'))}/{len(c)}"
for s in sys.argv[1:]:
    D = f"{R}/{s}/cmp"; row = [s[:48]]
    for v in ("base", "new"):
        m = (J(f"{D}/{v}/manifest.json") or {}).get("counts") or {}
        row += [f"{v}: exp{open(f'{D}/{v}.log/export.exit').read().strip() if os.path.exists(f'{D}/{v}.log/export.exit') else '?'}"
                f" sheets{m.get('deformables_surface', 0)} sc{m.get('cloth_self_collision', 0)}",
                rest(J(f"{D}/{v}/isaac_check.json")), l1(J(f"{D}/l1_{v}/level1_result.json"))]
    print(" | ".join(row))

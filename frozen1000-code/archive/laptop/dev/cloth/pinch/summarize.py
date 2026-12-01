"""Collect pinch.json files into one table: python3 summarize.py <root> (looks for */pinch*/pinch.json)."""
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
rows = []
for p in sorted(root.glob("**/pinch.json")):
    r = json.loads(p.read_text())
    w = r.get("worst_during_grasp", {}) or {}
    h = r.get("at_hold_end", {}) or {}
    rows.append({
        "run": str(p.parent.relative_to(root)), "points": r.get("points"), "skin": r.get("skin_points"),
        "finite": r.get("finite"), "held": r.get("held"), "slip_mm": None if r.get("slip_m") is None else round(1e3 * r["slip_m"], 1),
        "grip_v": r.get("n_grip_vertices"), "fold_max": round(w.get("fold_deg_max", 0), 1),
        "e>120_hold": h.get("edges_fold_over_120"), "crease>60_m_hold": round(h.get("crease_len_m_over_60", 0), 2),
        "crease>120_m_hold": round(h.get("crease_len_m_over_120", 0), 3),
        "stretch_max": round(w.get("stretch_max", 0), 3), "area_min": round(w.get("area_ratio_min", 0), 3),
        "ms/step": r.get("ms_per_step"), "overrides": " ".join(r.get("overrides", [])), "err": r.get("error"),
    })
keys = list(rows[0]) if rows else []
print(" | ".join(keys))
for r in rows:
    print(" | ".join(str(r[k]) for k in keys))
json.dump(rows, open(root / "pinch_summary.json", "w"), indent=1)

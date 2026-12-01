"""gen_fix.py SID RUN [NOTE]: write ~/rss/fixes1c/SID/FIX.md from SID/RUN/pack_result.json (fixer 1c, a1 packed bags)."""
import json, sys
from pathlib import Path

sid, run = sys.argv[1], sys.argv[2]
note = sys.argv[3] if len(sys.argv) > 3 else ""
d = Path.home() / "rss" / "fixes1c" / sid
r = json.loads((d / run / "pack_result.json").read_text())
L = []
L.append(f"{sid}: a1 packed-bag goal draped in Isaac (fixer 1c, 2026-11-13). Run: {run}.")
L.append("Why: the film-pipeline goal had film points inside the items, so Isaac ejected them and containment read 0.")
L.append("Method (isaac_pack.py; plan approved by the coordinator, rulings (a) and (b) of 2026-11-13):")
L.append("- Each bag sits at its goal placement, built from its own flat rest shape. The rest shape is unchanged.")
L.append("- The items rest on the bottom film and are held during the drape.")
L.append("- The top film starts as a tent at least contactOffset + 1 mm clear of the items. Seams start at the items' mid-height,")
L.append("  and the start shape is relaxed to the rest edge lengths.")
L.append(f"- PhysX drapes it for {r.get('drape_s')} s.")
L.append("- Gate: no film point inside any item, and each containment(item, bag) passes, measured with the evaluator's own code.")
L.append("- Level 1 runs in the same session using the unchanged level1.run.")
L.append(f"Bundle: {r['bundle']}")
L.append("Goal-pose tweaks (minor; they keep the task's items and bags):")
for it, v in (r.get("items") or {}).items():
    L.append(f"- {it} in {v['bag']}: moved {v['shift_along_normal_m']*1000:+.2f} mm along the bag normal to rest on {v['rests_on']}")
for b, v in (r.get("layout") or {}).items():
    L.append(f"- {b}: layout {json.dumps(v)}")
if (r.get("cfg") or {}).get("why"):
    L.append(f"- per-scene config: {json.dumps(r['cfg'])}")
L.append("Bags:")
for b, v in (r.get("layers") or {}).items():
    L.append(f"- {b}: tent {v.get('tent_mode')}, height {v.get('tent_height_m')} m;"
             f" start stretch max {v.get('tent_edge_stretch_max')} (before relaxing: {v.get('tent_edge_stretch_max_unrelaxed')});"
             f" top film start clearance {v.get('start_min_top_film_item_distance_m')}"
             + (f"; NOTE {v['tent_clear_note']}" if v.get("tent_clear_note") else ""))
g = r.get("gate") or {}
L.append(f"Gate: {'PASS' if g.get('pass') else 'FAIL'} (film points inside items: {g.get('film_points_inside_items') or 0}).")
l1 = r.get("level1") or {}
L.append(f"Level 1 (same session): pass={l1.get('pass')} stable={l1.get('stable')} failing={l1.get('failing')}")
L.append(f"Wall time: {r.get('t_total_s')} s on one L4.")
if note:
    L.append(note)
(d / "FIX.md").write_text("\n".join(L) + "\n")
print("\n".join(L))

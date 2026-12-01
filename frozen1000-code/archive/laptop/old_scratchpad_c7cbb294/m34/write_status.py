"""Write ~/Desktop/frozen1000_missing34_status.csv from requalify_l4k.json, briefs.json and rebuild results
(rebuild_results.json, written by pull_rebuilds.py when present)."""
import csv, json
from pathlib import Path
M = Path(__file__).resolve().parent
OUT = Path.home() / "Desktop/frozen1000_missing34_status.csv"
br = json.load(open(M / "briefs.json"))
rq = {x["pkg"].split("__", 1)[1]: x for x in json.load(open(M / "requalify_l4k.json"))}
rb = json.load(open(M / "rebuild_results.json")) if (M / "rebuild_results.json").exists() else {}
UNTRACE = {"0ebed0ea016d4819a9b14222c9d2e3db": "source video /data/EgoInfinity-data/factory10/jobs/0ebed0ea.../source.mp4 is not on the NAS or laptop (not in sim_ready_sources, eval_frames, manifest); cannot rebuild"}
MECH = {"plug": "plugged_into is voter-only (socket has no plug mechanism)", "unplug": "unplugged_from is voter-only (no plug mechanism)",
        "band": "wrapped_around (rubber band) not modelled", "bag": "bag seal / sealed not modelled", "snap": "pin+cap attached is voter-only (no snap)",
        "stamp": "stamped_with (ink) voter-only"}
rows = []
for bid, b in br.items():
    q = rq.get(bid)
    r = rb.get(bid) or {}
    if bid == "347354e9644a4dc1b9c3da23c5a4ba88":
        found = "found (NAS rss/_dropped_isaacfail_20261109 + rss/_incomplete; bucket to_gcp/redo)"
        loc = "/mnt/nas/Finished_Scenes/rss/_dropped_isaacfail_20261109/egoinfinity__347354e9644a4dc1b9c3da23c5a4ba88"
        isaac, l1 = "FAIL (re-export 2026-11-07 failed Isaac; soft tag moves 425 mm)", "not run (scene fails Isaac)"
        note = "found but unusable; band binding not modelled -> RSS rebuild"
    else:
        found = "found (NAS Restored_Frozen1000_20261111; bucket to_gcp/redo)"
        loc = f"/mnt/nas/Finished_Scenes/Restored_Frozen1000_20261111/{b['pkg']}"
        isaac = "PASS (rest: finite, stable, 0 moved)" if q and q.get("verdict") == "ISAAC_OK" else (q or {}).get("verdict", "?")
        l1 = (q or {}).get("l1", "?") + (f" ({q.get('n_numeric_checks')} numeric checks)" if q else "")
        note = f"restored package OK in Isaac but {MECH.get(b['kind'], b['kind'])}: does not meet the model-every-mechanism rule -> RSS rebuild"
        if bid in UNTRACE:
            note = f"restored package OK in Isaac but {MECH.get(b['kind'])}; NOT REBUILDABLE: {UNTRACE[bid]}"
    if r:
        found = "rebuilt (RSS, " + r.get("state", "") + ")" if r.get("state") else found
        if r.get("location"): loc = r["location"]
        if r.get("isaac"): isaac = r["isaac"]
        if r.get("l1"): l1 = r["l1"]
        if r.get("note"): note = r["note"]
    rows.append({"scene": b["frozen_scene_id"], "found_or_rebuilt": found, "location": loc, "isaac_pass": isaac,
                 "level1_verdict": l1, "note": note})
rows.sort(key=lambda x: x["scene"])
with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), "rows ->", OUT)

"""stale_table.py: base vs dev table for the stale-pass scenes (run in ~/rss/dev/cloth on E)."""
import json, sys
from pathlib import Path
extra = {"openaoe__raw_019ff123-c45d-44a9-96bd-2ad714aad6eb_seg_3__t0163": ("out/base_s1_prodchk", "out/dev_s1_prodchk"),
         "openaoe__raw_019ff276-7c5a-43d4-82be-f79a29a8f44e_seg_1__t0054": ("out/base_s2_prodchk", "out/dev_s2b_prodchk")}

def one(d):
    d = Path(d)
    try:
        j = json.loads((d / "isaac_check.json").read_text())
    except Exception:
        return "missing", None
    m = json.loads((d / "manifest.json").read_text()) if (d / "manifest.json").exists() else {}
    df = j.get("deformables", [])
    mot = [x["max_point_motion_m"] for x in df]
    worst = max((v if v == v else float("inf") for v in mot), default=0.0)
    fin = all(x["finite"] for x in df) and j.get("finite", True)
    nover = sum(1 for v in mot if not v < 0.1)
    nsim = sum(1 for x in df if not x["simulated"] and not x.get("fully_pinned"))
    drop = max((x["lowest_point_drop_m"] for x in df if x["lowest_point_drop_m"] == x["lowest_point_drop_m"]), default=0.0)
    log = Path(str(d).replace("_prodchk", "") + ".logs/isaac_export.log")
    blew = log.exists() and "stopped being finite" in log.read_text(errors="ignore")
    rt = None
    try:
        rt = json.loads((Path(str(d).replace("_prodchk", "")) / "roundtrip.json").read_text()).get("ok")
    except Exception:
        pass
    s = (f'{j.get("tolerance")} soft={worst:.3f}m n>0.1={nover} notsim={nsim} drop={drop:.3f} '
         f'rigid={j.get("max_rest_drift_m", 0) or 0:.4f}m fin={fin} mech={j.get("mechanisms_ok")} '
         f'fit={len(m.get("soft_rest_fit", {}))} esc_def={len(m.get("escaped_deformables", {}))} '
         f'esc_body={m.get("counts", {}).get("escaped_bodies_reset_to_built", 0)} diverged={blew} '
         f'settle={m.get("settle", {}).get("exported_as_built", False)} rt={rt}')
    return s, j.get("tolerance")

ids = [l.strip() for l in open("stale19.txt") if l.strip()]
tot = {"base": {}, "dev": {}}
for s in ids:
    b, dv = extra.get(s, (f"out/stale_base__{s}", f"out/stale_dev__{s}"))
    rb, tb = one(b); rd, td = one(dv)
    tot["base"][tb] = tot["base"].get(tb, 0) + 1; tot["dev"][td] = tot["dev"].get(td, 0) + 1
    print(f"{s}\n  BASE {rb}\n       dir {Path(b).resolve()}\n  DEV  {rd}\n       dir {Path(dv).resolve()}")
print("totals", tot)

"""flip_sample.py <list> <n> <seed>: rescore delivered NAS isaac_check.json files (numbers only, no simulation) with
the dev isaac_check rules; prints delivered verdict -> dev verdict, and why."""
import json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import isaac_check as dev  # noqa: E402
NAS = Path("/mnt/nas/Finished_Scenes/rss")
ids = [l.strip() for l in open(sys.argv[1]) if l.strip()]
random.Random(int(sys.argv[3])).shuffle(ids)
n = int(sys.argv[2]); seen = 0; flips = []
for s in ids:
    f = NAS / s / "isaac" / "isaac_check.json"
    try:
        j = json.loads(f.read_text())
    except Exception:
        continue
    if not j.get("deformables"):
        continue
    seen += 1
    r = dev.rescore(j)
    worst = max(j["deformables"], key=lambda d: d.get("max_point_motion_m") if d.get("max_point_motion_m") == d.get("max_point_motion_m") else 1e18)
    tag = "FLIP" if bool(j.get("ok")) != bool(r.get("ok")) else "same"
    print(f'{tag} {s[:62]:62} delivered={j.get("ok")}/{j.get("tolerance")} motion_tol_in_report={j.get("deform_motion_tol_m")} '
          f'-> dev={r.get("ok")}/{r.get("tolerance")} worst={worst["prim"].rsplit("/",1)[-1]} {worst.get("max_point_motion_m")} m')
    if seen >= n:
        break

"""isum.py <isaac_check.json> [prefix]: ok/tolerance, worst soft motion and drop, rigid drift, n deformables over 0.1 m."""
import json, sys
j = json.load(open(sys.argv[1])); pre = sys.argv[2] if len(sys.argv) > 2 else ""
d = [x for x in j.get("deformables", []) if x["prim"].split("/")[-1].startswith(pre)]
mo = sorted(d, key=lambda x: -(x.get("max_point_motion_m") or 0))
dr = sorted(d, key=lambda x: -(x.get("lowest_point_drop_m") or 0))
over = sum(1 for x in d if (x.get("max_point_motion_m") or 0) >= 0.1)
fin = all(x.get("finite", True) for x in d)
ns = [x["prim"].split("/")[-1] for x in d if not x.get("simulated", True)]
print(f"ok={j.get('ok')} tol={j.get('tolerance')} rigid_drift={j.get('max_rest_drift_m')} soft={len(d)} over0.1={over} finite={fin} notsim={ns[:5]}"
      f" worst_motion={mo[0]['prim'].split('/')[-1]}:{mo[0]['max_point_motion_m']}" if mo else "",
      f"worst_drop={dr[0]['prim'].split('/')[-1]}:{dr[0]['lowest_point_drop_m']}" if dr else "")

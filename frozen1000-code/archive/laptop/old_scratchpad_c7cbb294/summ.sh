# usage: summ.sh <name>  -- print gate summary of ~/rss/dev/rods/out/<name>
ssh -o BatchMode=yes scene-creation-2 "cd ~/rss/dev/rods/out && cat $1.run; python3 - $1" <<'PY' 2>&1 | grep -v Pseudo
import json, sys
d = sys.argv[1]
def load(n):
    try: return json.load(open(f"{d}/{n}.json"))
    except Exception as e: return {"missing": str(e)[:80]}
m = load("manifest"); c = m.get("counts", {})
print("COUNTS", {k: v for k, v in c.items() if k.startswith("rod") or k in ("bodies", "joints", "cable_joints")})
print("UNSUPPORTED", m.get("unsupported"))
print("VALID", load("validation").get("ok"), load("validation").get("errors", [])[:3])
r = load("roundtrip"); print("RT", {k: r.get(k) for k in ("ok", "max_pose_error_m", "max_rest_drift_m", "worst_drift", "missing")})
i = load("isaac_check"); print("IC", {k: i.get(k) for k in ("ok", "strict_ok", "tolerance", "error", "rigid_bodies_in_stage", "rigid_bodies_parsed_by_physx", "max_start_pose_error_m", "max_rest_drift_m", "max_rope_drift_m", "n_bodies_over_rest_tol", "finite", "missing")})
print("IC worst", i.get("worst_drift"), i.get("worst_pose", [])[:2])
print("DEFORM", [(x["prim"].rsplit("/",1)[-1], x["lowest_point_drop_m"], x["simulated"]) for x in i.get("deformables", [])][:8])
g = load("grain_check"); print("GRAIN", g.get("ok"), g.get("error"))
PY

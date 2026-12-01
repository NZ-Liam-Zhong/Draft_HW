import json, sys
for f in sys.argv[1:]:
    try:
        j = json.load(open(f))
    except Exception:
        print(f, "missing"); continue
    d = j.get("deformables", [])
    key = lambda x: x["max_point_motion_m"] if x["max_point_motion_m"] == x["max_point_motion_m"] else 1e18
    worst = max(d, key=key) if d else None
    over = sum(1 for x in d if not (x["max_point_motion_m"] < 0.1))
    ns = sum(1 for x in d if not x["simulated"] and not x.get("fully_pinned"))
    fin = all(x["finite"] for x in d)
    drop = max((x["lowest_point_drop_m"] for x in d if x["lowest_point_drop_m"] == x["lowest_point_drop_m"]), default=0)
    w = f'{worst["prim"].split("/")[-1]} {worst["max_point_motion_m"]}' if worst else "-"
    print(f'{f}: ok={j.get("ok")} tol={j.get("tolerance")} rigid_ok={j.get("rigid_ok")} def_ok={j.get("deformables_ok")} '
          f'mech_ok={j.get("mechanisms_ok")} n_def={len(d)} all_def_finite={fin} worst_def={w} n_def_over_0.1m={over} '
          f'not_sim={ns} max_drop={drop:.4f} rigid_drift={j.get("max_rest_drift_m", 0) or 0:.4f} '
          f'worst_rigid={(j.get("worst_drift") or [{}])[0].get("body","-")} pose={j.get("max_start_pose_error_m")} err={j.get("error")}')

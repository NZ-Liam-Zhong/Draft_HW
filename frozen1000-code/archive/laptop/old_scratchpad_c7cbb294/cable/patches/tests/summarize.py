"""summarize.py synth|scenes: JSON summary of the probes / exports under /home/rss/rss/dev/cable/out."""
import glob, json, os, sys
O = "/home/rss/rss/dev/cable/out"
KEYS = ["ok", "strict_ok", "tolerance", "max_rest_drift_m", "max_start_pose_error_m", "max_rope_drift_m", "rigid_ok",
        "mechanisms_ok", "deformables_ok", "rigid_bodies_in_stage"]


def isaac(d):
    out = {}
    for n in ("validation", "roundtrip", "isaac_check", "grain_check"):
        try:
            j = json.load(open(f"{d}/{n}.json"))
        except Exception:
            out[n] = None
            continue
        out[n] = {k: j.get(k) for k in KEYS if k in j} if n == "isaac_check" else j.get("ok")
        if n == "isaac_check":
            out[n]["worst_drift"] = (j.get("worst_drift") or [])[:2]
            out[n]["mechanisms"] = [(m.get("name"), m.get("ok"), m.get("errors")) for m in j.get("mechanisms") or []]
    return out


if sys.argv[1] == "synth":
    res = {}
    for f in sorted(glob.glob(f"{O}/synth_T_*.log")):
        tag = os.path.basename(f)[6:-4]
        rows = [json.loads(l) for l in open(f, errors="replace") if l.startswith("{")]
        bad = [r for r in rows if r["nonfinite"]]
        last = rows[-1] if rows else {}
        res[tag] = {"steps": last.get("step"), "nonfinite_at": bad[0]["step"] if bad else None,
                    "rod_max_from_start_m": (last.get("rod_from_start") or [None, None])[1],
                    "rigid_max_from_start_m": (last.get("rigid_from_start") or [None, None])[1],
                    "rod_last_block_m": (last.get("rod_block") or [None, None])[1]}
        d = f"{O}/{tag}/isaac"
        if os.path.isdir(d):
            res[tag]["isaac"] = isaac(d)
    print(json.dumps(res, indent=1))
else:
    res = {}
    for d in sorted(glob.glob(f"{O}/*/")):
        sc = os.path.basename(d.rstrip("/"))
        for kind in ("prod", "reg", "mj", "rf", "rf_base"):
            if os.path.isdir(f"{d}{kind}"):
                res.setdefault(sc, {})[kind] = isaac(f"{d}{kind}")
    print(json.dumps(res, indent=1))

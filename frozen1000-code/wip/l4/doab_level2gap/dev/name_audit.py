"""Audit gap passes for the 2026-11-13 name-map bug (level2.py built the check scene without the bundle's pose map).

For each op key sid__gK given (passed ops that ran on THIS VM), resolve every object name its group checks use with
doab_eval's own resolver (Scene.parts_of), once with the twin info the run had (no bundle -> no pose map) and once
with the bundle-keyed info (pose map), the fixed path. Same prims for every name -> the measurement was identical,
the pass holds. Different -> the op must be re-run. Prints one JSON line per op.

    <isaac python.real> name_audit.py KEY [KEY ...]
"""
import json
import sys
from pathlib import Path

HOME = Path.home()
RSS = HOME / "rss"
sys.path.insert(0, str(RSS / "isaac_doab"))
import doab_eval as de  # noqa: E402
from pxr import Usd  # noqa: E402

LIVE = RSS / "robosimstudio" / "examples" / "live" / "twins"
CACHE = Path("/tmp/gap_name_audit")
CACHE.mkdir(exist_ok=True)
NAME_ARGS = ("a", "b", "frame", "object", "target", "body")


def audit(key, group):
    sid, k = key.rsplit("__g", 1)
    tw = LIVE / f"{sid}__level2gap_g{k}"
    bundle = RSS / "doab_level2gap" / key / "src" / "isaac"
    if not (tw / "task.json").exists() or not (bundle / "manifest.json").exists():
        return {"key": key, "verdict": "missing", "twin": tw.exists(), "bundle": bundle.exists()}
    checks = json.loads((tw / "task.json").read_text())["success"]["checks"]
    names = sorted({v for i in group if 0 <= i < len(checks) for a, v in (checks[i].get("args") or {}).items()
                    if a in NAME_ARGS and isinstance(v, str) and not v.startswith("/")})
    info_old = de.load_twin_info(tw, cache=CACHE / f"{sid}.nomap.json")
    info_new = de.load_twin_info(tw, cache=CACHE / f"{sid}.map.json", bundle=bundle)
    stage = Usd.Stage.Open(str(bundle / "scene.usda"))
    out = {"key": key, "names": names, "pose_map": len(info_new.get("pose_map") or {}),
           "pose_map_error": str(info_new.get("pose_map_error") or "")[:80], "diff": {}}
    sc_old = de.Scene(bundle, tw, stage, twin_info=info_old, physx=None)
    sc_new = de.Scene(bundle, tw, stage, twin_info=info_new, physx=None)
    for n in names:
        try:
            po = sc_old.parts_of(n)
        except Exception as e:  # noqa: BLE001
            po = f"ERR {str(e)[:60]}"
        try:
            pn = sc_new.parts_of(n)
        except Exception as e:  # noqa: BLE001
            pn = f"ERR {str(e)[:60]}"
        if po != pn:
            out["diff"][n] = {"old": po, "new": pn}
    if out["pose_map"] == 0:
        out["verdict"] = "no_map"     # the map could not be built: nothing to compare against
    else:
        out["verdict"] = "differs" if out["diff"] else "same"
    return out


def main():
    jobs = json.loads(Path(sys.argv[1]).read_text())    # {key: [group check indices]}
    for key, group in jobs.items():
        try:
            r = audit(key, group)
        except Exception as e:  # noqa: BLE001
            r = {"key": key, "verdict": "error", "error": str(e)[:300]}
        print("AUDIT " + json.dumps(r, default=str), flush=True)


if __name__ == "__main__":
    main()

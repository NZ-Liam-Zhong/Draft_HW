"""fr_apply_start.py -- carry a fixer's START change (isaac_pack --start) into a fresh film export (film agent, 2026-11-15).

    <isaac python> fr_apply_start.py OUT_DIR START_DIR TWIN_DIR [--doab ~/rss/isaac_doab]

START_DIR = the isaac_pack --start output dir (only gate-passing outputs are accepted):
  start_poses.json  {"frame": "world", "quat_order": "wxyz", "bodies": {name: {path, pos, quat}}, "other_moved_bodies": {path: {pos, quat}}}
  goal.json         {"deformable_points": {bag: {file: <bag>_points.npy, frame: world, n}}, "_isaac_pack": {"gate": true, ...}}
                    (start_film.json is accepted under that name too) + the .npy files it names
Writes into OUT_DIR/scene.usda with the evaluator's own writers (level1.apply_deformable_points: sim mesh + same-count
visual meshes, velocities zeroed, volume bind pose, seal/stick strips carried with the lips; level1.set_world_pose for the
bodies, velocities zeroed). Nothing else changes. Record: OUT_DIR/start_change.json (start_change: isaac_pack_start,
md5 of every start file, what was written). Exit 0 applied, 1 refused/failed (start_change.json has the reason).
The film gates (rest/isaac_check strict, roundtrip, bag test, L1) then run on the changed bundle as usual.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

args = [a for a in sys.argv[1:] if not a.startswith("--")]
doab = Path(sys.argv[sys.argv.index("--doab") + 1]) if "--doab" in sys.argv else Path.home() / "rss/isaac_doab"
if "--doab" in sys.argv:
    args.remove(str(doab))
out, sdir, twin = map(lambda p: Path(p).resolve(), args[:3])
md5 = lambda p: hashlib.md5(p.read_bytes()).hexdigest()
rec: dict = {"start_change": "isaac_pack_start", "start_dir": str(sdir), "files": {}, "applied": False}


def done(code: int, msg: str | None = None):
    if msg:
        rec["error"] = msg
    (out / "start_change.json").write_text(json.dumps(rec, indent=1))
    print("FR_APPLY_START " + json.dumps({k: rec.get(k) for k in ("applied", "error", "bodies_written", "deformables_written")}), flush=True)
    sys.exit(code)


try:
    sp_f = sdir / "start_poses.json"
    gj_f = next((sdir / n for n in ("start_film.json", "goal.json") if (sdir / n).exists()), None)
    if not sp_f.exists() and gj_f is None:
        done(1, "START_DIR has neither start_poses.json nor goal.json/start_film.json (isaac_pack --start output); "
                "a *_GATE_FAILED.json output is never applied")
    sp = json.loads(sp_f.read_text()) if sp_f.exists() else {}
    gj = json.loads(gj_f.read_text()) if gj_f else {}
    if gj and (gj.get("_isaac_pack") or {}).get("gate") is False:
        done(1, f"{gj_f.name}: isaac_pack gate false")
    if gj.get("poses"):
        done(1, f"{gj_f.name} has goal 'poses' -- a GOAL file, not a start (isaac_pack --start writes poses to start_poses.json)")
    for f in [sp_f, gj_f] + [sdir / v["file"] for v in (gj.get("deformable_points") or {}).values() if isinstance(v, dict) and v.get("file")]:
        if f is not None and f.exists():
            rec["files"][f.name] = md5(f)
        elif f is not None:
            done(1, f"missing start file {f.name}")
    rec["start_md5"] = hashlib.md5(json.dumps(rec["files"], sort_keys=True).encode()).hexdigest()
    rec["source"] = sp.get("source")
    sys.path.insert(0, str(doab))
    import level1 as L1  # noqa: E402

    app = L1.start_app(0)
    import doab_eval as de  # noqa: E402

    manifest = json.loads((out / "manifest.json").read_text())
    usd = out / manifest.get("stage", "scene.usda")
    rec["scene_usda_md5_before"] = md5(usd)
    stage = L1.open_stage(usd, use_context=False)
    info = de.load_twin_info(twin, bundle=out)
    pre = de.Scene(out, twin, stage, twin_info=info, physx=None, manifest=manifest)
    log: dict = {}
    nb = 0
    if sp:
        if sp.get("frame", "world") != "world" or sp.get("quat_order", "wxyz") != "wxyz":
            done(1, f"start_poses frame/quat_order {sp.get('frame')}/{sp.get('quat_order')} (world/wxyz expected)")
        for name, b in list((sp.get("bodies") or {}).items()) + [(k, {**v, "path": k}) for k, v in (sp.get("other_moved_bodies") or {}).items()]:
            path = b.get("path") or name
            if not stage.GetPrimAtPath(path):
                done(1, f"start body {name}: no prim {path} in the export")
            q = b["quat"]
            L1.set_world_pose(stage, path, b["pos"], [q[1], q[2], q[3], q[0]])
            nb += 1
    rec["bodies_written"] = nb
    if gj.get("deformable_points"):
        g = {"deformable_points": gj["deformable_points"], "_dir": str(sdir)}
        shaped = L1.apply_deformable_points(stage, g, pre, log)
        rec["deformables_written"] = shaped
        rec["deformable_log"] = log.get("deformable_points")
        if log.get("errors") or len(shaped) != len(gj["deformable_points"]):
            done(1, f"start film write: {log.get('errors')}")
    stage.GetRootLayer().Save()
    rec["scene_usda_md5_after"] = md5(usd)
    rec["applied"] = True
    done(0)
except SystemExit:
    raise
except Exception as exc:  # noqa: BLE001
    import traceback
    rec["traceback"] = traceback.format_exc()[-2000:]
    done(1, f"{type(exc).__name__}: {exc}")

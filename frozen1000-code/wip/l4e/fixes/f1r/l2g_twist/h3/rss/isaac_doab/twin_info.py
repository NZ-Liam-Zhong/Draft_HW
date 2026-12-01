"""Dump a twin's task-relevant names from its scene.py (run with RoboSimStudio's venv python).

    <rss venv python> twin_info.py <twin_dir> <out.json> [<isaac bundle dir>]

With the bundle: ``pose_map`` {scene name: [exported prim paths]} -- the scene is BUILT (as the exporter does,
run_scene_file + its 100-step settle) and each named thing's bodies are matched to the manifest's
body_poses_xyz_xyzw by start position (nearest within 2 mm; else within 10 mm when unambiguous, flagged);
``pose_map_issues`` lists names that match nothing or ambiguously.

Writes {"cell", "surface_frame", "regions": {name: {frame, xy_ranges, z_range}},
"bodies": {name: {cavity, static, kind}}, "robot", "mechanisms": {name: type}}.
Only reads scene.py's `scene` object; nothing is built or simulated.
"""
from __future__ import annotations

import json
import os
import runpy
import sys
from pathlib import Path


VERSION = 6
MATCH_TOL_M = 2e-3
LOOSE_TOL_M = 1e-2


def _remap_foreign_assets(twin):
    """scene.py files carry ABSOLUTE asset paths of the host and twin copy that wrote them (977511c0:
    /autodl-fs/.../twins/<sid>__codex/assets/dustpan_collision_00.obj): a path that does not exist here is looked
    up in THIS twin -- its part after the twins/<name>/ component, else assets/<basename> -- before failing
    (2026-11-13, the 1800 s name-map re-score). Existing paths are untouched."""
    import robosimstudio.paths as rp

    orig = rp.resolve_path
    if getattr(orig, "_twin_remap", False):
        return

    def resolve_path(path):
        c = Path(str(path)).expanduser()
        if c.is_absolute() and not c.exists():
            parts = c.parts
            alts = []
            if "twins" in parts:
                i = len(parts) - 1 - parts[::-1].index("twins")
                if i + 2 < len(parts):
                    alts.append(twin.joinpath(*parts[i + 2:]))
            alts.append(twin / "assets" / c.name)
            for alt in alts:
                if alt.exists():
                    return alt.resolve()
        return orig(path)

    resolve_path._twin_remap = True
    rp.resolve_path = resolve_path
    for m in list(sys.modules.values()):
        if getattr(m, "resolve_path", None) is orig:
            m.resolve_path = resolve_path


def build_scene(twin):
    """scene.py executed AND built once, as the exporter does (run_scene_file)."""
    sys.path.insert(0, str(Path.home() / "rss" / "robosimstudio"))
    from robosimstudio_real2sim_agent.scenefile import run_scene_file

    (twin / "run").mkdir(exist_ok=True)
    return run_scene_file(twin / "scene.py")


def pose_map(info, scene, twin, bundle, loaded=None):
    import numpy as np

    manifest = json.loads((bundle / "manifest.json").read_text())
    poses = manifest.get("body_poses_xyz_xyzw") or {}
    keys = list(poses)
    P = np.array([poses[k][:3] for k in keys], float)
    if loaded is None:
        loaded = build_scene(twin)
    sim = loaded.sim

    def body_q():
        try:
            return np.asarray(sim.pipeline.state_0.body_q.numpy(), float)
        except Exception:  # noqa: BLE001
            q = getattr(sim, "_body_q", None)
            return np.asarray(q() if callable(q) else q, float)

    built = body_q()
    settled = None
    try:
        sim.run(100).sync()
        settled = body_q()
    except Exception as exc:  # noqa: BLE001
        info["pose_map_settle_error"] = f"{type(exc).__name__}: {exc}"
    out, issues = {}, {}
    for name in sim.names():
        try:
            bodies = [int(b) for b in sim[name].bodies]
        except Exception:  # noqa: BLE001
            continue
        if not bodies:
            continue
        paths, notes = [], []
        for b in bodies:
            best = None
            for q in [x for x in (settled, built) if x is not None]:
                if b >= len(q) or not np.all(np.isfinite(q[b][:3])):
                    continue
                d = np.linalg.norm(P - q[b][:3], axis=1)
                order = np.argsort(d)
                cand = (float(d[order[0]]), float(d[order[1]]) if len(order) > 1 else float("inf"), keys[order[0]])
                if best is None or cand[0] < best[0]:
                    best = cand
            if best is None:
                notes.append(f"body {b}: no finite pose")
                continue
            d0, d1, key = best
            if d0 <= MATCH_TOL_M and d1 > MATCH_TOL_M:
                paths.append(key)
            elif d0 <= MATCH_TOL_M:
                paths.append(key)
                notes.append(f"body {b}: ambiguous ({key} at {d0 * 1e3:.2f} mm, next at {d1 * 1e3:.2f} mm)")
            elif d0 <= LOOSE_TOL_M and d1 > 3 * d0:
                paths.append(key)
                notes.append(f"body {b}: loose match {key} at {d0 * 1e3:.1f} mm")
            else:
                notes.append(f"body {b}: nothing within {MATCH_TOL_M * 1e3:.0f} mm (nearest {key} at {d0 * 1e3:.1f} mm)")
        if paths:
            out[name] = list(dict.fromkeys(paths))
        if notes:
            issues[name] = notes
    info["pose_map"], info["pose_map_issues"] = out, issues


def main() -> int:
    alarm = int(os.environ.get("DOAB_TWIN_INFO_ALARM_S", "0") or 0)
    if alarm > 0:
        import signal

        signal.signal(signal.SIGALRM, signal.SIG_DFL)  # default action: the process ends, even inside a C call
        signal.alarm(alarm)
    twin, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    sys.path.insert(0, str(twin))
    os.chdir(twin)
    import robosimstudio as rss

    _remap_foreign_assets(twin)
    loaded = None
    if len(sys.argv) > 3:
        # the pose-map pass: execute scene.py ONCE, through the build (a second execution in one process fails
        # where scene.py writes USD assets: "A layer already exists" -- GX011453's asset_builder)
        loaded = build_scene(twin)
        scene = loaded.scene
    else:
        g = runpy.run_path(str(twin / "scene.py"), run_name="twin_scene")
        scene = g.get("scene")
        if not isinstance(scene, rss.Scene):
            scene = next(v for v in g.values() if isinstance(v, rss.Scene))
    info = {"cell": scene.cell, "regions": {}, "bodies": {}, "mechanisms": {}, "robot": None}
    try:
        from robosimstudio.scene.frames import surface_frame
        from robosimstudio.scene.registry import get_cell

        info["surface_frame"] = [float(v) for v in surface_frame(get_cell(scene.cell) if scene.cell else None)]
    except Exception as exc:  # noqa: BLE001
        info["surface_frame_error"] = f"{type(exc).__name__}: {exc}"
    for r in scene.regions:
        info["regions"][r.name] = {"frame": r.frame, "xy_ranges": [float(v) for v in r.xy_ranges],
                                   "z_range": [float(v) for v in r.z_range]}
    for s in scene._specs:
        name = getattr(s, "name", None)
        if not name:
            continue
        cav = getattr(s, "cavity", None)
        info["bodies"][name] = {"cavity": [float(v) for v in cav] if cav else None,
                                "static": bool(getattr(s, "static", False)), "kind": type(s).__name__}
        hv = getattr(s, "half", None) or getattr(getattr(s, "shape", None), "half_extents", None) \
            or getattr(s, "half_extents", None)
        try:
            if hv is not None and len(hv) == 3:
                info["bodies"][name]["half"] = [float(x) for x in hv]
        except Exception:  # noqa: BLE001
            pass
        av = getattr(s, "asset", None)
        av = getattr(av, "path", av)
        if av is not None:
            info["bodies"][name]["asset"] = str(av) if isinstance(av, (str, Path)) else type(av).__name__
        qv = getattr(s, "quat", None)
        try:
            if qv is not None and len(qv) == 4:
                info["bodies"][name]["quat"] = [float(x) for x in qv]
        except Exception:  # noqa: BLE001
            pass
        for attr in ("xform", "pose", "at"):  # the first one that is set (a StaticSpec's place is its xform)
            v = getattr(s, attr, None)
            try:
                if v is not None and len(v) >= 3 and any(abs(float(x)) > 1e-12 for x in list(v)[:3]):
                    info["bodies"][name]["pose"] = [float(x) for x in list(v)[:7]]
                    break
            except Exception:  # noqa: BLE001
                pass
        if "pose" not in info["bodies"][name]:
            for attr in ("xform", "pose", "at"):
                v = getattr(s, attr, None)
                try:
                    if v is not None and len(v) >= 3:
                        info["bodies"][name]["pose"] = [float(x) for x in list(v)[:7]]
                        break
                except Exception:  # noqa: BLE001
                    pass
    # Aliases: a body from a .usd/.usda asset is exported under the asset's own rigid-body prim name (e.g.
    # old_black_toner -> cartridge), de-duplicated in spec order (cartridge, cartridge_2, ...) like the exporter.
    info["aliases"], seen = {}, {}
    try:
        from pxr import Usd, UsdPhysics

        for s in scene._specs:
            asset = getattr(s, "asset", None)
            path = getattr(asset, "path", asset) if asset is not None else None
            if not path or not str(path).endswith((".usd", ".usda", ".usdc")):
                continue
            st = Usd.Stage.Open(str(path))
            names = [p.GetName() for p in st.Traverse() if p.HasAPI(UsdPhysics.RigidBodyAPI)]
            if not names:
                # a static asset: the exporter flattens its children into /root/Static (white_bin -> floor, left,
                # right, ... de-duplicated as floor_2 ...): keep their base names to find them by place later
                root = st.GetDefaultPrim() or next(iter(st.GetPseudoRoot().GetChildren()), None)
                kids = [c.GetName() for c in (root.GetChildren() if root else [])]
                if kids and s.name in info["bodies"]:
                    info["bodies"][s.name]["static_children"] = kids
                continue
            names_out = []
            for n in names:
                k = seen.get(n, 0) + 1
                seen[n] = k
                names_out.append(n if k == 1 else f"{n}_{k}")
            info["aliases"][s.name] = names_out
    except Exception as exc:  # noqa: BLE001
        info["aliases_error"] = f"{type(exc).__name__}: {exc}"
    for m in scene.mechanisms:
        info["mechanisms"][m.name] = getattr(m, "type", type(m).__name__)
    if scene._robot is not None:
        info["robot"] = scene._robot.label
    if len(sys.argv) > 3:
        try:
            pose_map(info, scene, twin, Path(sys.argv[3]).resolve(), loaded)
        except Exception as exc:  # noqa: BLE001
            import traceback

            info["pose_map_error"] = f"{type(exc).__name__}: {exc}: {traceback.format_exc()[-800:]}"
    import hashlib

    info["version"] = VERSION
    info["scene_py_sha1"] = hashlib.sha1((twin / "scene.py").read_bytes()).hexdigest()
    out.write_text(json.dumps(info, indent=1))
    print(json.dumps({k: (len(v) if isinstance(v, dict) else v) for k, v in info.items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

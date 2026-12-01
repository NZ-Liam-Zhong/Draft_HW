"""Dump a twin's task-relevant names from its scene.py (run with RoboSimStudio's venv python).

    <rss venv python> twin_info.py <twin_dir> <out.json>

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


def main() -> int:
    twin, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    sys.path.insert(0, str(twin))
    os.chdir(twin)
    g = runpy.run_path(str(twin / "scene.py"), run_name="twin_scene")
    import robosimstudio as rss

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
        for attr in ("pose", "at", "xform"):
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
    out.write_text(json.dumps(info, indent=1))
    print(json.dumps({k: (len(v) if isinstance(v, dict) else v) for k, v in info.items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

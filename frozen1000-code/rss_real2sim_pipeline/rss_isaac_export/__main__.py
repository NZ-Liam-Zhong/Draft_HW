"""Export a RoboSimStudio twin (or any scene.py) to an Isaac-loadable USD bundle.

    python -m rss_isaac_export <twin folder or scene.py> --out <dir> [--settle 0]

Builds the scene exactly as the live page does (``run_scene_file``), optionally
steps it, writes ``<out>/scene.usda`` + ``manifest.json`` + ``textures/``, then
runs the structural validator and writes ``validation.json``. Exit 1 if the
validator fails.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .usd_export import ExportOptions, export_sim
from .validate import validate


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="rss_isaac_export")
    ap.add_argument("scene", help="twin folder (with scene.py) or a scene.py path")
    ap.add_argument("--out", required=True)
    ap.add_argument("--settle", type=int, default=100,
                    help="control steps to run before exporting, so drives reach their targets as on the live page")
    ap.add_argument("--world", type=int, default=0)
    ap.add_argument("--mesh-approx", default="convexHull", choices=["convexHull", "convexDecomposition", "sdf"])
    ap.add_argument("--format", default="usda", choices=["usda", "usd", "usdc"])
    ap.add_argument("--solver", default="TGS", choices=["TGS", "PGS"],
                    help="PhysX solver; a re-export keeps the delivered export's (its manifest's \"solver\")")
    ap.add_argument("--rods", default="physical", choices=["physical", "visual"],
                    help="SuperDex rods as capsule chains (physical) or frozen visual-only snapshots (visual)")
    ap.add_argument("--cloth-sim-edge", type=float, default=None,
                    help="cloth: split the simulation mesh to about this median edge length [m] (default: as built)")
    ap.add_argument("--cloth-render", default="subdiv", choices=["sim", "skinned", "subdiv"],
                    help="cloth render geometry: the sim mesh, a Loop mesh skinned on it, or renderer subdivision")
    ap.add_argument("--cloth-render-levels", type=int, default=1)
    ap.add_argument("--cloth-iterations", type=int, default=None)
    ap.add_argument("--cloth-rest-bend", default="auto", choices=["auto", "flat", "rest"])
    ap.add_argument("--deformable-rigid-material-api", action="store_true",
                    help="old behaviour: UsdPhysics.MaterialAPI on deformable materials (PhysX then ignores them)")
    ap.add_argument("--cloth-bend", default="calibrated", help='calibrated | capped | none | <number>')
    args = ap.parse_args(argv)
    try:
        cloth_bend = float(args.cloth_bend)
    except ValueError:
        cloth_bend = args.cloth_bend

    raw_argv = list(sys.argv[1:] if argv is None else argv)
    start_cwd = os.getcwd()
    path = Path(args.scene).resolve()
    scene_py = path / "scene.py" if path.is_dir() else path
    # A twin imports helper modules from its own folder.
    sys.path.insert(0, str(scene_py.parent))
    os.chdir(scene_py.parent)
    from robosimstudio_real2sim_agent.scenefile import run_scene_file

    # The file runs as module "scene" but nothing registers that module, and a dataclass defined in it looks its
    # module up (sys.modules["scene"].__dict__): the export raised AttributeError where the live page built it
    # (egoinfinity 3d41b9b4, 2026-11-04). An empty stand-in is all dataclasses needs.
    import types

    sys.modules.setdefault("scene", types.ModuleType("scene"))
    # A twin's own assets/ is searched first: a scene naming "assets/bottle.obj" (relative to its folder) built on
    # its page but failed here, the resolver searching the library's asset roots only (D, 2026-11-04).
    import robosimstudio.paths as _paths

    _roots = _paths._candidate_roots
    _paths._candidate_roots = lambda: [scene_py.parent, *_roots()]
    # A texture path baked into an asset on the host that built the twin (a USD naming
    # /home/shadeform/.../twins/<name>/assets/label.png) does not exist here: the file itself is in this twin's
    # assets/. Look there by name before giving up (019fd648, 019fe6be, 2026-11-05).
    import robosimstudio.core.render.finish as _finish

    _texture_path = _finish.texture_path

    def _texture_path_here(texture: str) -> str:
        try:
            return _texture_path(texture)
        except FileNotFoundError:
            name = os.path.basename(str(texture))
            for cand in (scene_py.parent / "assets" / name, scene_py.parent / name):
                if name and cand.is_file():
                    return str(cand.resolve())
            raise

    _finish.texture_path = _texture_path_here
    # Twins are copied without their run/ folder (page state); a scene that writes a log there while it builds
    # (caryx EM1-0956: run/build_stack.log) then failed to export. An empty run/ is all it needs.
    (scene_py.parent / "run").mkdir(exist_ok=True)
    try:
        import robosimstudio.solvers.render.rtx as _rtx

        _rtx.texture_path = _texture_path_here
    except Exception:  # noqa: BLE001 - the RTX renderer is optional on a host without it
        pass
    loaded = run_scene_file(scene_py)
    sim = loaded.sim
    # The specs (materials of cloth, sponges, heaps...) live on the rss.Scene the file built, not on the sim.
    sim._rss_source_scene = loaded.scene
    if args.settle:
        sim.run(args.settle).sync()
        # A settle that diverged (dev 2026-11-07): RoboSimStudio's own sticky non-finite flag. Its state is not a
        # settled scene but wreckage (019ff276: the XPBD towel 65-150 km wide, rings thrown 0.7-50 m), and what of
        # it the per-body resets keep (things under ESCAPE_M) differs run to run. Export the scene as built instead
        # (a fresh process, --settle 0, as the runner does for a settle that cannot finish); the manifest says so.
        finite = getattr(sim, "state_is_finite", None)
        if callable(finite) and not finite() and os.environ.get("RSS_SETTLE_DIVERGED_AS_BUILT", "1") != "0":
            print(f"settle of {args.settle} steps went non-finite: exporting the scene as built (--settle 0)",
                  flush=True)
            new = []
            it = iter(raw_argv)
            for a in it:
                if a == "--settle":
                    next(it, None)
                elif not a.startswith("--settle="):
                    new.append(a)
            os.chdir(start_cwd)
            os.environ["RSS_SETTLE_DIVERGED_FROM"] = str(args.settle)
            sys.stdout.flush()
            os.execv(sys.executable, [sys.executable, "-m", "rss_isaac_export", *new, "--settle", "0"])
    opts = ExportOptions(world=args.world, dynamic_mesh_approximation=args.mesh_approx, file_name=f"scene.{args.format}",
                         solver_type=args.solver, rods=args.rods,
                         cloth_sim_edge_m=args.cloth_sim_edge, cloth_render=args.cloth_render,
                         cloth_render_levels=args.cloth_render_levels, cloth_solver_iterations=args.cloth_iterations, cloth_rest_bend=args.cloth_rest_bend,
                         cloth_bend=cloth_bend, deformable_rigid_material_api=args.deformable_rigid_material_api)
    manifest = export_sim(sim, args.out, opts)
    if os.environ.get("RSS_SETTLE_DIVERGED_FROM") and not args.settle:
        mp = Path(args.out) / "manifest.json"
        try:
            m = json.loads(mp.read_text())
            m["settle"] = {"requested_steps": int(os.environ["RSS_SETTLE_DIVERGED_FROM"]), "diverged": True,
                           "exported_as_built": True}
            m.setdefault("notes", []).append(
                f"RoboSimStudio's {os.environ['RSS_SETTLE_DIVERGED_FROM']}-step settle went non-finite: exported as "
                "built (no settle). The twin does not hold its own state; fix it in RoboSimStudio.")
            mp.write_text(json.dumps(m, indent=2))
        except Exception as exc:  # noqa: BLE001
            print(f"could not mark the manifest: {exc}", flush=True)
    report = validate(Path(args.out) / opts.file_name)
    (Path(args.out) / "validation.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({"counts": manifest["counts"], "unsupported": manifest["unsupported"],
                      "validation_ok": report["ok"], "errors": report["errors"][:10]}, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

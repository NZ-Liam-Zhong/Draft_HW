"""Structural checks on an exported stage with plain ``pxr`` -- no Isaac, no GPU.

These catch what makes Isaac refuse or mis-simulate a stage before it ever
reaches a GPU host: dangling joint targets, non-finite transforms, a rigid body
with no mass source, missing assets, wrong units. ``isaac_check.py`` is the
second gate, run inside Isaac Sim itself.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path


_CORE_MDL = frozenset(  # Base MDL library shipped with Isaac Sim / RTX
    f"{n}.mdl" for n in ("OmniGlass", "OmniGlass_Opacity", "OmniPBR", "OmniPBR_Opacity", "OmniPBR_ClearCoat",
                         "OmniPBR_ClearCoat_Opacity", "OmniPBRBase", "OmniSurface", "OmniSurfaceLite",
                         "OmniSurfaceBlend", "OmniEmissive", "OmniHair"))


def validate(stage_file: str | Path) -> dict:
    from pxr import Sdf, Usd, UsdGeom, UsdPhysics

    stage_file = Path(stage_file)
    errors: list[str] = []
    warnings: list[str] = []
    stage = Usd.Stage.Open(str(stage_file))
    if stage is None:
        return {"ok": False, "errors": [f"cannot open {stage_file}"], "warnings": []}
    if UsdGeom.GetStageUpAxis(stage) != UsdGeom.Tokens.z:
        errors.append("up axis is not Z")
    if UsdGeom.GetStageMetersPerUnit(stage) != 1.0:
        errors.append("metersPerUnit is not 1")
    if not stage.GetDefaultPrim():
        errors.append("no default prim")
    scenes = [p for p in stage.Traverse() if p.IsA(UsdPhysics.Scene)]
    if len(scenes) != 1:
        errors.append(f"{len(scenes)} physics scenes (want 1)")

    bodies, colliders, joints, roots = 0, 0, 0, 0
    body_paths = set()
    for prim in stage.Traverse():
        if prim.HasAPI(UsdPhysics.RigidBodyAPI):
            bodies += 1
            body_paths.add(prim.GetPath())
            for anc in prim.GetPath().GetAncestorsRange():
                if anc != prim.GetPath() and stage.GetPrimAtPath(anc).HasAPI(UsdPhysics.RigidBodyAPI):
                    errors.append(f"nested rigid body {prim.GetPath()} under {anc}")
                    break
            has_collider = any(d.HasAPI(UsdPhysics.CollisionAPI) for d in Usd.PrimRange(prim))
            mass = UsdPhysics.MassAPI(prim).GetMassAttr().Get() if prim.HasAPI(UsdPhysics.MassAPI) else None
            kin = UsdPhysics.RigidBodyAPI(prim).GetKinematicEnabledAttr().Get()
            if not has_collider and not mass and not kin:
                warnings.append(f"{prim.GetPath()}: no collider and no mass (PhysX will give it a default)")
        if prim.HasAPI(UsdPhysics.CollisionAPI):
            colliders += 1
        if prim.HasAPI(UsdPhysics.ArticulationRootAPI):
            roots += 1
        if prim.IsA(UsdPhysics.Joint):
            joints += 1
            j = UsdPhysics.Joint(prim)
            for rel in (j.GetBody0Rel(), j.GetBody1Rel()):
                for t in rel.GetTargets():
                    if t not in body_paths and not stage.GetPrimAtPath(t).HasAPI(UsdPhysics.RigidBodyAPI):
                        errors.append(f"{prim.GetPath()}: target {t} is not a rigid body")
            if not j.GetBody1Rel().GetTargets():
                errors.append(f"{prim.GetPath()}: no body1")
        if prim.IsA(UsdGeom.Xformable):
            try:
                m = UsdGeom.Xformable(prim).GetLocalTransformation()
                if any(not math.isfinite(v) for row in m for v in row):
                    errors.append(f"{prim.GetPath()}: non-finite transform")
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{prim.GetPath()}: transform unreadable ({exc})")
        for attr in prim.GetAttributes():
            if attr.GetTypeName() == Sdf.ValueTypeNames.Asset:
                v = attr.Get()
                if v and v.path:
                    if Path(v.path).is_absolute():
                        errors.append(f"{prim.GetPath()}.{attr.GetName()}: absolute asset path {v.path}")
                    elif (attr.GetName() == "info:mdl:sourceAsset" and v.path in _CORE_MDL
                          and not (stage_file.parent / v.path).exists()):
                        # Isaac/RTX built-in material (Base library), found on the MDL search path, not a file
                        warnings.append(f"{prim.GetPath()}.{attr.GetName()}: built-in MDL {v.path} (resolved by Isaac)")
                    elif not (stage_file.parent / v.path).exists():
                        errors.append(f"{prim.GetPath()}.{attr.GetName()}: missing asset {v.path}")
    if bodies == 0 and colliders == 0:
        errors.append("stage has no physics at all")
    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "rigid_bodies": bodies,
        "colliders": colliders,
        "joints": joints,
        "articulation_roots": roots,
    }


if __name__ == "__main__":
    report = validate(sys.argv[1])
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["ok"] else 1)

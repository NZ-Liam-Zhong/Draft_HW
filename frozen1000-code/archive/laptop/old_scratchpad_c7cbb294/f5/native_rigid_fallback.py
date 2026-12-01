"""Rigid simplification in a new USD overlay; source layers are never edited."""
import hashlib
import json
import math
from pathlib import Path
import shutil

from tools import deformable_contract as dc
from tools.native_work_queue import atomic_json, file_sha
from tools.native_rigid_materials import _record_value


def author(stage, object_root, mass_kg=None, *, object_id, physics_type, reason):
    """Author in the caller's edit target (normally its session layer).

    RemoveAPI alone loses unregistered Omni/PhysX tokens on CPU. Sdf list editing
    deletes weaker apiSchemas items, including multiple-apply instances, explicitly.
    """
    import numpy as np
    from scipy.spatial import ConvexHull, QhullError
    from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics
    if isinstance(stage, Sdf.Layer): stage = Usd.Stage.Open(stage)
    root = stage.GetPrimAtPath(object_root)
    if not root or not root.IsA(UsdGeom.Xform): raise ValueError('Rigid fallback needs an object root Xform')
    changes = []; colliders = []; volume = 0.
    def change(path, parameter, before, after):
        changes.append(dict(object_id=object_id, path=str(path), parameter=parameter, before=_record_value(before), after=_record_value(after), reason=reason))
    # Converter meshes have guide purpose; keep the real render geometry.
    prims = list(Usd.PrimRange(root))
    for prim in prims:
        if not prim or not prim.IsActive(): continue
        path = prim.GetPath()
        tokens = sorted(t for t in dc.applied_schemas(prim) if any(w in t.lower() for w in dc.DEFORMABLE_WORDS))
        for attr in prim.GetAttributes():
            name = attr.GetName().lower()
            if any(w in name for w in dc.DEFORMABLE_WORDS) and name.endswith('enabled') and attr.GetTypeName() == Sdf.ValueTypeNames.Bool:
                old = attr.Get(); attr.Set(False); change(path, attr.GetName(), old, False)
        # Compose deletes in this edit target, never mutate source specs.
        spec = Sdf.CreatePrimInLayer(stage.GetEditTarget().GetLayer(), path)
        op = spec.GetInfo('apiSchemas') or Sdf.TokenListOp()
        kept = [t for t in op.GetAddedOrExplicitItems() if t not in tokens]
        op = Sdf.TokenListOp.Create(prependedItems=kept, deletedItems=sorted(set(op.deletedItems) | set(tokens)))
        spec.SetInfo('apiSchemas', op)
        if tokens: change(path, 'apiSchemas.delete', tokens, [])
        if prim != root and prim.HasAPI(UsdPhysics.RigidBodyAPI):
            prim.RemoveAPI(UsdPhysics.RigidBodyAPI); change(path, 'PhysicsRigidBodyAPI', True, False)
        if prim != root and (prim.GetTypeName() == 'TetMesh' or
                (prim.IsA(UsdGeom.Mesh) and UsdGeom.Imageable(prim).GetPurposeAttr().Get() == 'guide')):
            prim.SetActive(False); change(path, 'active', True, False)
    cache = UsdGeom.XformCache()
    for prim in Usd.PrimRange(root):
        if not prim.IsA(UsdGeom.Mesh): continue
        mesh = UsdGeom.Mesh(prim); points = mesh.GetPointsAttr().Get()
        if not points: raise ValueError('Rigid fallback mesh has no points: ' + str(prim.GetPath()))
        # Principal axes detect tilted as well as axis-aligned thin sheets, in metres.
        matrix = np.asarray(cache.GetLocalToWorldTransform(prim)); local_points = np.asarray(points)
        world = (np.c_[local_points, np.ones(len(points))] @ matrix)[:, :3]
        center = world.mean(0); _, _, axes = np.linalg.svd(world - center, full_matrices=False)
        if np.linalg.det(axes) < 0: axes[-1] *= -1
        local = (world - center) @ axes.T; lo = local.min(0); hi = local.max(0)
        thin = float(min(hi - lo)) < .001
        api = UsdPhysics.CollisionAPI.Apply(prim)
        old = api.GetCollisionEnabledAttr().Get(); api.CreateCollisionEnabledAttr().Set(not thin)
        mode = 'convexHull' if physics_type == 'cloth' or thin else 'convexDecomposition'
        previous = UsdPhysics.MeshCollisionAPI(prim).GetApproximationAttr().Get()
        UsdPhysics.MeshCollisionAPI.Apply(prim).CreateApproximationAttr().Set(mode)
        change(prim.GetPath(), 'physics:approximation', previous, mode)
        change(prim.GetPath(), 'physics:collisionEnabled', old, not thin)
        path = str(prim.GetPath())
        if thin:
            size = np.maximum(hi - lo, .002); midpoint = center + ((lo + hi) / 2) @ axes
            collider = UsdGeom.Cube.Define(stage, path + '/__RigidFallbackCollider')
            collider.CreateSizeAttr(1.); collider.CreateVisibilityAttr('invisible')
            # Cube is parented to the mesh: cancel its world transform, preserving the visual pose.
            matrix = Gf.Matrix4d(1.)
            for i in range(3):
                for j in range(3): matrix[i, j] = float(axes[i, j] * size[i])
            matrix.SetTranslateOnly(Gf.Vec3d(*midpoint))
            matrix = matrix * cache.GetLocalToWorldTransform(prim).GetInverse()
            UsdGeom.Xformable(collider).AddTransformOp().Set(matrix)
            UsdPhysics.CollisionAPI.Apply(collider.GetPrim()).CreateCollisionEnabledAttr(True)
            volume += float(np.prod(size)); path = str(collider.GetPath())
            change(path, 'collider', None, {'shape': 'Cube', 'size_m': size.tolist(), 'visibility': 'invisible'})
        else:
            try: volume += float(ConvexHull(world).volume)
            except QhullError as exc: raise ValueError('Rigid fallback hull has no volume') from exc
        colliders.append({'path': path, 'visual_mesh': str(prim.GetPath()), 'approximation': 'Cube' if thin else mode})
    if not colliders or volume <= 0: raise ValueError('Rigid fallback has no finite collider volume')
    if mass_kg is None: mass_kg = 400. * volume
    if type(mass_kg) not in (int, float) or not math.isfinite(mass_kg) or mass_kg <= 0: raise ValueError('Invalid manifest fallback mass')
    body = UsdPhysics.RigidBodyAPI.Apply(root)
    change(object_root, 'physics:rigidBodyEnabled', body.GetRigidBodyEnabledAttr().Get(), True)
    change(object_root, 'physics:kinematicEnabled', body.GetKinematicEnabledAttr().Get(), False)
    body.CreateRigidBodyEnabledAttr(True); body.CreateKinematicEnabledAttr(False)
    mass = UsdPhysics.MassAPI.Apply(root); old = mass.GetMassAttr().Get(); mass.CreateMassAttr(float(mass_kg))
    # Reset the soft-body mass frame to the schema fallbacks (= computed from the colliders), never a value-block: a blocked
    # centerOfMass/diagonalInertia has no value at all, and PhysX then builds the actor from undefined mass-frame data
    # (kinematic pose readback with a random component zeroed, NaN on the first dynamic step; eval_1__a176627b, 2026-11-13).
    inf = float('inf')
    for attr, fallback in ((mass.CreateDiagonalInertiaAttr(), Gf.Vec3f(0., 0., 0.)),
                           (mass.CreateCenterOfMassAttr(), Gf.Vec3f(-inf, -inf, -inf))):
        value = attr.Get(); change(object_root, attr.GetName(), list(value) if value is not None else None, list(fallback)); attr.Set(fallback)
    change(object_root, 'physics_type', physics_type, 'rigid'); change(object_root, 'mass_kg', old, mass_kg)
    return {'object_id': object_id, 'path': object_root, 'from': physics_type, 'to': 'rigid', 'reason': reason,
            'mass_kg': mass_kg, 'colliders': colliders, 'changes': changes,
            'producer_sha256': file_sha(__file__)}


def build(row, receipts, folder):
    """Package a session overlay for existing rigid workers and the portable bundler.

    USDZ packaging copies dependencies; it does not rewrite the original archive.
    The lane's source is this derived package so the worker's visual guard also
    covers invisible thickness colliders. The receipt binds the unchanged source.
    """
    from pxr import Sdf, Usd
    source = Path(row['original_dir']) / row['usd']
    if file_sha(source) != row['source_files_sha256'][row['usd']]: raise ValueError('Rigid fallback source changed')
    identity = hashlib.sha256(json.dumps({'source': file_sha(source), 'objects': receipts}, sort_keys=True, allow_nan=False).encode()).hexdigest()[:16]
    output = Path(folder) / identity / 'original'; output.mkdir(parents=True, exist_ok=True)
    pointer = Path(row['original_dir']).parent / 'current.json'
    if pointer.is_file():
        expected = row.get('source_pointer_sha256', row.get('current_pointer_sha256'))
        if expected is not None and file_sha(pointer) != expected: raise ValueError('Rigid fallback source pointer changed')
        shutil.copyfile(pointer, output.parent / 'current.json')
    target = output / 'native_package/scene.usdz'; target.parent.mkdir(exist_ok=True)
    if not target.exists():
        stage = Usd.Stage.Open(str(source)); stage.SetEditTarget(stage.GetSessionLayer())
        existing = {r['object_id'] for r in row.get('rigid_fallback', [])}
        for r in receipts:
            if r['object_id'] in existing: continue
            author(stage, r['path'], r['mass_kg'], object_id=r['object_id'], physics_type=r['from'], reason=r['reason'])
        layer = Sdf.Layer.CreateAnonymous('rigid-fallback.usda'); layer.TransferContent(stage.GetSessionLayer())
        # Stage metadata is root-layer metadata, not inherited from sublayers.
        for key in ('upAxis', 'metersPerUnit', 'kilogramsPerUnit', 'defaultPrim', 'timeCodesPerSecond', 'framesPerSecond', 'startTimeCode', 'endTimeCode'):
            value = stage.GetMetadata(key)
            if value is not None: layer.pseudoRoot.SetInfo(key, value)
        layer.subLayerPaths = ['./source/' + row['usd']]
        overlay = output / 'rigid_fallback.usda'; layer.Export(str(overlay))
        temporary = target.with_name('scene.partial.usdz')
        # Nest exact source bytes. Generic USD localization can rewrite weaker
        # layers; the ZipFileWriter only supplies USDZ alignment and packaging.
        temporary.unlink(missing_ok=True)
        writer = Sdf.ZipFileWriter.CreateNew(str(temporary))
        writer.AddFile(str(overlay), 'rigid_fallback.usda')
        for name, digest in row['source_files_sha256'].items():
            if Path(name).suffix not in ('.usd', '.usda', '.usdc', '.usdz'): continue
            src = Path(row['original_dir']) / name
            if file_sha(src) != digest: raise ValueError('Rigid fallback dependency changed')
            writer.AddFile(str(src), 'source/' + name)
        writer.Save(); temporary.replace(target)
    files = {'native_package/scene.usdz': file_sha(target)}
    for name, digest in row['source_files_sha256'].items():
        if name == row['usd'] or name == dc.RECEIPT_RELATIVE: continue
        if Path(name).suffix in ('.usd', '.usda', '.usdc', '.usdz'): continue
        src = Path(row['original_dir']) / name
        if file_sha(src) != digest: raise ValueError('Rigid fallback source document changed')
        dst = output / name; dst.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(src, dst); files[name] = digest
    receipt = {'schema': 'ego.native_rigid_fallback/1', 'source_usd': str(source), 'source_sha256': file_sha(source),
               'derived_usdz_sha256': file_sha(target), 'objects': receipts,
               'producer_sha256': file_sha(__file__)}
    atomic_json(output / 'rigid_fallback.json', receipt)
    packaged = Usd.Stage.Open(str(target))
    if not verify(packaged, receipts): raise ValueError('Rigid fallback package differs from its receipt')
    selected = Usd.Stage.CreateInMemory(); selected.GetRootLayer().subLayerPaths = [str(target.resolve())]
    for key in ('upAxis', 'metersPerUnit', 'kilogramsPerUnit', 'defaultPrim', 'timeCodesPerSecond', 'framesPerSecond', 'startTimeCode', 'endTimeCode'):
        value = packaged.GetMetadata(key)
        if value is not None: selected.SetMetadata(key, value)
    overlay = output / 'selected.usda'; selected.GetRootLayer().Export(str(overlay))
    result = {**row, 'original_dir': str(output.resolve()), 'usd': 'native_package/scene.usdz', 'source_files_sha256': files,
              'rigid_fallback': receipts, 'rigid_fallback_receipt': str(output / 'rigid_fallback.json'),
              'selected_overlay_path': str(overlay), 'selected_overlay_sha256': file_sha(overlay),
              'stage_metadata_source_sha256': files['native_package/scene.usdz'],
              'physics_configuration': {**row.get('physics_configuration', {}), 'source_passthrough': True}}
    result.pop('deformable_conversion', None)
    result['physics_configuration'].pop('deformable_conversion_receipt_sha256', None)
    for key in ('cached_native_usd', 'cached_after_usd', 'worker_selected_usd'): result.pop(key, None)
    result['task_documents'] = [{**d, 'path': str(output / d['member'])} for d in row.get('task_documents', [])]
    if row.get('source_task_path'): result['source_task_path'] = str(output / Path(row['source_task_path']).relative_to(row['original_dir']))
    return result


def verify(stage, receipts, *, parameters=True):
    from pxr import Usd, UsdPhysics
    if not stage or stage.GetCompositionErrors(): return False
    for r in receipts:
        root = stage.GetPrimAtPath(r['path'])
        if not root or not root.HasAPI(UsdPhysics.RigidBodyAPI): return False
        body = UsdPhysics.RigidBodyAPI(root)
        if body.GetRigidBodyEnabledAttr().Get() is not True or body.GetKinematicEnabledAttr().Get() is not False: return False
        mass = UsdPhysics.MassAPI(root).GetMassAttr().Get()
        if parameters and (mass is None or not math.isclose(mass, r['mass_kg'], rel_tol=1e-6)): return False
        if any(root.GetAttribute(n).Get() is None for n in ('physics:centerOfMass', 'physics:diagonalInertia')):
            return False  # value-blocked mass frame
        for prim in Usd.PrimRange(root):
            if dc.backend_class(dc.applied_schemas(prim)): return False
            if prim != root and prim.HasAPI(UsdPhysics.RigidBodyAPI): return False
        for c in r['colliders']:
            prim = stage.GetPrimAtPath(c['path'])
            if not prim or not prim.HasAPI(UsdPhysics.CollisionAPI): return False
            if UsdPhysics.CollisionAPI(prim).GetCollisionEnabledAttr().Get() is False: return False
            if c['approximation'] == 'Cube':
                if prim.GetTypeName() != 'Cube': return False
            elif parameters and UsdPhysics.MeshCollisionAPI(prim).GetApproximationAttr().Get() != c['approximation']: return False
    return True

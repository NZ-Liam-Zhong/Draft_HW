from pathlib import Path
p = Path.home() / "rss/fixes/convert_eval.py"; s = p.read_text()
if "def _world_mesh_any" in s:
    print("already"); raise SystemExit
s = s.replace("def world_mesh(stage, body_path):", "def _world_mesh_strict(stage, body_path, any_mesh=False):", 1)
s = s.replace("""        if not p.IsA(UsdGeom.Mesh) or UsdGeom.Imageable(p).ComputeVisibility() == 'invisible':
            continue
        if p.HasAPI(UsdPhysics.CollisionAPI) and 'collision' in p.GetName():
            continue""", """        if not p.IsA(UsdGeom.Mesh) or (not any_mesh and UsdGeom.Imageable(p).ComputeVisibility() == 'invisible'):
            continue
        if not any_mesh and p.HasAPI(UsdPhysics.CollisionAPI) and 'collision' in p.GetName():
            continue""", 1)
s = s.replace("\ndef ray_z(", '''

def world_mesh(stage, body_path):
    """fix-VM (2026-11-12): visual meshes as before; a body with none (only collision/invisible meshes) uses those."""
    V, F, o, r = _world_mesh_strict(stage, body_path)
    return (V, F, o, r) if len(V) else _world_mesh_strict(stage, body_path, any_mesh=True)


def _world_mesh_any(stage, body_path):
    return _world_mesh_strict(stage, body_path, any_mesh=True)


def ray_z(''', 1)
compile(s, str(p), "exec"); p.write_text(s); print("patched")

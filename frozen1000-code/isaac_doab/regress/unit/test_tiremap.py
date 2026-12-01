import sys, types, tempfile, os
from pathlib import Path
pk = types.ModuleType("robosimstudio"); rp = types.ModuleType("robosimstudio.paths")
def orig(path):
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(str(path))
    return p
rp.resolve_path = orig; pk.paths = rp
user = types.ModuleType("rigid_entity_like"); user.resolve_path = orig  # a module that imported it by name
sys.modules.update({"robosimstudio": pk, "robosimstudio.paths": rp, "rigid_entity_like": user})
sys.path.insert(0, sys.argv[1]); import twin_info as ti
twin = Path(tempfile.mkdtemp()) / "egoinfinity__x__level1"; (twin / "assets").mkdir(parents=True)
(twin / "assets" / "dustpan_collision_00.obj").write_text("o")
ti._remap_foreign_assets(twin)
foreign = "/autodl-fs/data/rss/shared/robosimstudio/examples/live/twins/egoinfinity__x__codex/assets/dustpan_collision_00.obj"
try:
    got = sys.modules["rigid_entity_like"].resolve_path(foreign)
    print("TIREMAPTEST foreign absolute asset path -> this twin's copy", "PASS" if got == (twin / "assets" / "dustpan_collision_00.obj").resolve() else f"FAIL {got}")
except Exception as e:
    print("TIREMAPTEST foreign absolute asset path -> this twin's copy", f"FAIL {e}")
try:
    rp.resolve_path("/nowhere/at/all.obj"); print("TIREMAPTEST a path found nowhere still fails", "FAIL")
except FileNotFoundError:
    print("TIREMAPTEST a path found nowhere still fails", "PASS")

import sys, types
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import doab_eval as de
info = de.load_twin_info(Path("twin").resolve(), bundle=Path("isaac").resolve())
print("CACHE", info.get("version"), "pose_map" in info, info.get("pose_map_error"), info.get("pose_map_build_s"), sorted((info.get("layer_axes_detail") or {}).items())[:3])

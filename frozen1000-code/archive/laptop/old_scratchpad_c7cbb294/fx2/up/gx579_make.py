"""gx579_make.py PKG OUTDIR : staged doab for GX011579 (fixer2 2026-11-13).
1) OnTop(strip_k, machine_platen): the converter took the upper overhang's roof (z 0.8275) as the platen's support
   deck; the strips rest on the grooved BED under the overhang (top z 0.700). Region z and height threshold moved to
   the bed (native OnTop: |base - surface| <= 3 mm).
2) aligned_with_guide(strip_2, machine_platen) [voter-only] -> measured: the rear guide bar's front face (platen
   body frame), strip_2's centre-to-face distance along the guide normal = half its width (32.1 mm) + 0..3 mm gap,
   and its long axis parallel to the guide within 3 deg."""
import json, math, sys, shutil
from pathlib import Path
pkg, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
t = json.loads((pkg / "doab/task_rss.json").read_text())
PL = "/World/asset_0006/authored/base_link"; S1 = "/World/asset_0003/authored/base_link"; S2 = "/World/asset_0004/authored/base_link"
ORIG = (0.4902, 0.3828, 0.7552)               # platen origin (world, identity rotation)
BED = 0.700; HALF_T = 0.002                   # bed top, strip half thickness
d = (0.9131, -0.4078); n = (0.4078, 0.9131)   # guide direction / rear normal (world xy), yaw -24.06 deg
FACE_ACROSS, ALONG_MID = 0.5944, 0.2915       # guide front face (across = xy . n), guide/bed mid (along = xy . d)
face = (ALONG_MID * d[0] + FACE_ACROSS * n[0], ALONG_MID * d[1] + FACE_ACROSS * n[1], 0.7125)
face_body = [round(face[i] - ORIG[i], 4) for i in range(3)]
HALF_W2 = 0.0321                              # strip_2 half width (body x)
for c in t["success"]["checks"]:
    a = c["args"]["a"]
    if c["measure"] == "containment" and isinstance(c["args"].get("b"), dict) and c["args"]["b"].get("frame") == PL:
        old = c["args"]["b"]["z_range"]
        c["args"]["b"]["z_range"] = [round(BED + HALF_T - 0.003 - 0.0010 - ORIG[2], 4), round(BED + HALF_T + 0.003 + 0.006 - ORIG[2], 4)]
        c["fix_fixer2"] = f"z_range {old} -> {c['args']['b']['z_range']}: support = the platen BED (top z {BED}) under the overhang, not the overhang roof (0.8275)"
    if c["measure"] == "height" and a in (S1, S2):
        c["fix_fixer2"] = f"value {c['value']} -> {round(BED - 0.003, 4)}: base not below the BED top (was the overhang roof)"
        c["value"] = round(BED - 0.003, 4)
for lo_hi, op, v in (("gap_max", ">=", -(HALF_W2 + 0.003)), ("overlap_max", "<=", -(HALF_W2 - 0.0015))):
    t["success"]["checks"].append({"measure": "height", "args": {"a": S2, "b": PL, "point_a": [0, 0, 0], "point_b": face_body,
        "axis": [n[0], n[1], 0.0]}, "op": op, "value": round(v, 4), "hold_s": 1.0,
        "predicate": "aligned_with_guide", "pred_args": ["strip_2", "machine_platen"],
        "source": "fixer2 2026-11-13: voter clause aligned_with_guide measured. point_b = rear guide bar's front face (platen body "
                  "frame; guide bar yaw -24.06 deg, face 20 mm in front of its back, z 0.700-0.725). Value = strip_2 centre to the face "
                  "along the guide's rear normal; flush = -(half width 32.1 mm) with a 0..3 mm gap allowed (" + lo_hi + ")"})
t["success"]["checks"].append({"measure": "upright", "args": {"a": S2, "local_axis": [0, 1, 0], "world_axis": [d[0], d[1], 0.0], "unsigned": True},
    "op": ">=", "value": round(math.cos(math.radians(3)), 5), "hold_s": 1.0, "predicate": "aligned_with_guide", "pred_args": ["strip_2", "machine_platen"],
    "source": "fixer2 2026-11-13: aligned_with_guide yaw part: strip_2's long axis (body y) parallel to the guide bar within 3 deg"})
t["voter_converted"] = ["aligned_with_guide(strip_2, machine_platen) -> 3 measured checks (fixer2 2026-11-13)"]
(out / "task_rss.json").write_text(json.dumps(t, indent=1))
shutil.copy(pkg / "doab/doab_info.json", out / "doab_info.json")
# goal: strip_2 flush on the guide (0.5 mm gap), strip_1 in front of it, both on the bed under the overhang
def pose(across, along, gap=0.0):
    x = along * d[0] + across * n[0]; y = along * d[1] + across * n[1]
    yaw = math.atan2(-d[0], d[1])           # body +y -> d
    return [round(x, 5), round(y, 5), round(BED + HALF_T + 0.0005, 5), 0.0, 0.0, round(math.sin(yaw / 2), 6), round(math.cos(yaw / 2), 6)]
g = {"poses": {"strip_2": pose(FACE_ACROSS - HALF_W2 - 0.0005, ALONG_MID), "strip_1": pose(FACE_ACROSS - 2 * HALF_W2 - 0.0345 - 0.003, ALONG_MID)},
     "joints": {}, "mechanisms": {}}
(out / "goal_fixer2.json").write_text(json.dumps(g, indent=1)); print(json.dumps(g)); print("face_body", face_body)

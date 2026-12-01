"""mktask.py <W>: write <W>/<scene>/new/task.json = NAS task.json + mechanism_state checks (end state the task leaves),
and <W>/<scene>/new/report_add.md (the REPORT.md retrofit section)."""
import json, sys
from pathlib import Path

W = Path(sys.argv[1])
CHK = lambda n, v: {"measure": "mechanism_state", "args": {"a": n}, "op": "==", "value": v, "hold_s": 1.0,
                    "holds_at_start": False}
S = {
    "caryx__EM1-1076": (
        [CHK("charger_outlet_plug", "plugged")],
        "charger_outlet_plug (rss.plug, 12 N, built unplugged with its mated seat in target_socket_rear) must end "
        "plugged.",
        "- Added `rss.plug(\"charger_outlet_plug\", \"charger\", \"target_socket_rear\", break_force=12.0, "
        "state=\"unplugged\", mated=(0, 0.048, 0, 0.5, -0.5, -0.5, 0.5), insert_axis=(0, 1, 0))` (the plug the "
        "2026-11-04 retrofit proposed but could not build) and its mechanism_state check (`plugged`).\n"
        "- physics GENERIC (sticky contact) -> `rss.MUJOCO_500HZ`: the charger, its moulded USB cable (the scene's own "
        "fixed joint `cable_moulded_terminal`, kept as is) and the plug run in one MuJoCo island; the cable builds "
        "as a ball-joint capsule chain (library fix: cable-solver coupling, 2026-11-07)."),
    "openaoe__raw_019fd4f6-25db-422b-85d3-6c34d2ccd4ef_seg_1": (
        [CHK("shell_snap", "snapped"), CHK("battery_1_snap", "snapped"), CHK("battery_2_snap", "snapped"),
         CHK("battery_cover_snap", "snapped")] + [CHK(f"screw_{i}_joint", "seated") for i in range(1, 7)],
        "shell_snap, battery_1_snap, battery_2_snap and battery_cover_snap must end snapped and screw_1_joint.."
        "screw_6_joint seated (all built separate/loose with mated seats).",
        "- Kept the 2026-11-04 retrofit's mechanisms (6 `rss.screw` case screws into calculator_back with mated "
        "seats, `shell_snap`, `battery_1_snap`, `battery_2_snap`, `battery_cover_snap`, all built apart) and added "
        "their mechanism_state checks (snaps `snapped`, screws `seated`), which that retrofit never wrote.\n"
        "- physics: the retrofit's `MUJOCO_500HZ.with_backend('rod', vbd).with_backend('paper', vbd)` blew up in Isaac "
        "(wires thrown ~840 m). Now `MUJOCO_500HZ.with_backend('paper', vbd)`: the battery/speaker wires run on "
        "MuJoCo with the parts as ball-joint capsule chains (library fix: cable-solver coupling, 2026-11-07); the "
        "tissue stays on vbd."),
    "openaoe__raw_019fd9ec-2e3d-472f-bfa3-9a774c34e41e_seg_2__t0000": (
        [CHK("motor_snap", "snapped"), CHK("retaining_screw", "seated")],
        "motor_snap must end snapped and retaining_screw seated.",
        "- Kept the 2026-11-04 retrofit's mechanisms (`rss.snap('motor_snap', 'fan_base', 'motor', 8 N, separate, "
        "mated seat)` and `rss.screw('retaining_screw', 'screw_1', 'fan_base', loose)`) and added their "
        "mechanism_state checks (`snapped`, `seated`), which that retrofit never wrote.\n"
        "- physics: the retrofit's `MUJOCO_500HZ.with_backend('rod', vbd).with_backend('cloth', vbd)` blew up in Isaac "
        "(wires thrown ~2 km). Now `MUJOCO_500HZ.with_backend('cloth', vbd)`: the motor leads run on MuJoCo with the "
        "parts as ball-joint capsule chains (library fix: cable-solver coupling, 2026-11-07); the cloth stays on vbd."),
}
for s, (checks, note, rep) in S.items():
    t = json.load(open(W / s / "nas" / "task.json"))
    have = {json.dumps(c, sort_keys=True) for c in t["success"]["checks"]}
    for c in checks:
        if json.dumps(c, sort_keys=True) not in have: t["success"]["checks"].append(c)
    t["notes"] = (t.get("notes") or "").rstrip() + " Cable retrofit 2026-11-07: " + note
    out = W / s / "new"; out.mkdir(exist_ok=True)
    (out / "task.json").write_text(json.dumps(t, indent=2) + "\n")
    (out / "report_add.md").write_text("\n## Retrofit (cable-solver coupling, 2026-11-07)\n\n" + rep + "\n")
    print(s, len(t["success"]["checks"]), "checks")

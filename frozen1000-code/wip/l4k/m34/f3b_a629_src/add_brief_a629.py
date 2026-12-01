"""fixer3b 2026-11-13: add the m34 rebuild brief for egoinfinity__Video_a629d7a5bd9f (tray table) to briefs.json (run on l4k)."""
import json, shutil, time
from pathlib import Path
M = Path.home() / "rss/m34"; BJ = M / "briefs.json"
SEAT_RULE = (M / "seat_rule.txt").read_text()
TASK = "Interlock the white table leg frames, tighten the central screw and support-ring screws, turn the base upright, and place the round tray on top."
CHECKS = """- frame_interlock == snapped (the two leg frames interlocked, crossed)
- ring_fit == snapped (the support ring fitted to the frames)
- center_fastener == seated (the central screw through BOTH crossed frames at the crossing, seated)
- ring_fastener_1 .. ring_fastener_4 == seated (four screws holding the support ring)
- height(tray_top) > 1.2 m (the base stands upright on the desk with the round tray on top; desk top z = 0.75)
- distance(tray_top, support_ring) < 0.06 m (the tray rests on the frame top, at the ring)"""
core = f"""PREVIOUS ATTEMPTS (benchmark rebuild, user-approved 2026-11-13). This clip is benchmark scene
egoinfinity__Video_a629d7a5bd9f (a white metal tray table: two U-shaped tubular leg frames that cross at their
crossbars, a support ring screwed to the leg ends, and a round tray top).
Its earlier RSS twin failed Isaac Level 1 as SCENE DEFECT: the goal (assembled table standing upright) could not exist.
You build it fresh as an RSS twin. The scene ID stays the same: this is the SAME task.

THE TASK (keep it exactly; task.json "instruction" must be this sentence, unchanged):
{TASK}

Success checks of the earlier build (ALL must be in task.json as measured checks; only trivial threshold tweaks allowed):
{CHECKS}

WHY THE EARLIER BUILD WAS REJECTED (do not repeat any of these):
1. Both leg frames used ONE shared leg_frame asset and frame_interlock turned frame_b 90 deg about the frames' long
   (vertical) axis with NO offset, so the two crossbars sat at the same height and passed THROUGH each other at the
   crossing (intersecting tubes), instead of crossing one on the other or interlocking in slots.
2. center_fastener's axis was frame_a's local +z (horizontal, ACROSS frame_a's crossbar), which after the interlock
   is ALONG frame_b's crossbar: the seated screw sat 7 mm inside frame_b's tube (it was filtered only against
   frame_a), so its seated weld broke at once and the screw was thrown out (read loose). Laying frame_b aside made the
   screw seat fine: the crossing geometry alone was the fault.

THE CROSS-FRAME GEOMETRY (required; check it in your own scene before finishing). The clip (around t = 37-41 s)
shows the two U-frames upside down with their crossbars crossing at the centre and ONE screw head at the crossing:
- frame_b is frame_a turned 90 deg about the table's VERTICAL axis (the axis through the tray centre). The two
  crossbars cross at the centre either STACKED (one directly on the other, touching or with < 1 mm gap) or
  INTERLOCKED in matching half-depth slots (a real notch in each tube's collider, the notches facing each other).
  They must never intersect.
- All four legs have the SAME effective length: all four feet touch the desk at once when the table stands (or, for
  an upright table with the crossbars at the bottom, all four leg ends meet the support ring at one height). If the
  two frames share one shape, stacking makes one pair of legs longer by the tube diameter: give each frame its own
  asset (or use half-depth slots so the bars sit at one height). The table must not rock.
- The central screw passes through matching holes in BOTH crossbars at the crossing, its axis PERPENDICULAR to the
  plane of the crossed bars (i.e. the table's vertical axis). Each crossbar's collider has a real hole there (e.g.
  the tube hull split around it), hole diameter > screw diameter by >= 0.5 mm. The screw is long enough to pass
  through both bars (and engage its nut/thread as the clip shows), and its seated pose clears every tube it is not
  filtered against by >= 0.5 mm.
- The support ring sits on the four leg ends with its four screws through holes in the ring into the leg ends
  (each hole wider than its screw), and the round tray rests on the ring / leg ends, level.

MECHANISMS (all modelled; user rule: model EVERY mechanism the task needs; no voter-only or dropped checks):
- frame_interlock: rss.snap leg_frame_a/leg_frame_b with `mated` = the crossed pose above, built separate.
- ring_fit: rss.snap leg frame/support_ring, built separate.
- center_fastener: rss.screw (central screw through both crossbars), built loose with `mated` = its seated pose.
- ring_fastener_1..4: rss.screw (ring screws), built loose with `mated` = their seated poses.
Thread friction / crack torques as the earlier build (crack ~0.45-0.6 N m); no break_force shrunk to hide a clash.

{SEAT_RULE}
Applied here: put the WHOLE assembled table in its goal state (all five screws seated, both snaps snapped, base
upright on the desk, tray on top, nothing held), let it settle 1.5 s, and confirm every mechanism still reads
seated/snapped, no weld breaks and nothing moves. Every mated part must clear every collider it is not filtered
against by >= 0.5 mm.

The start state is the clip's: leg frames, support ring, tray top and screws loose on the desk (frames can start
upside down for assembly, as in the clip). Every check must be false at the start.
{{WINDOW_NOTE}}"""
b = json.loads(BJ.read_text())
shutil.copy(BJ, BJ.with_name(f"briefs.json.bak_fixer3b_a629_{time.strftime('%H%M')}"))
b["Video_a629d7a5bd9f"] = {"frozen_scene_id": "egoinfinity__Video_a629d7a5bd9f", "pkg": None, "kind": "snap",
    "task": TASK, "source": "00_READY/single_arm_workflows-2026-10-13/B_partial/screwing_fastening/holoassist/z157-aug-27-22-gladom_assemble/Export_py/Video_pitchshift.mp4",
    "window_s": [3.5, 93.5], "added_by": "fixer3b m34 route (user pre-approved, like the stool) 2026-11-13", "brief_core": core}
BJ.write_text(json.dumps(b, indent=1, ensure_ascii=False)); print("briefs", len(b), "brief chars", len(core))

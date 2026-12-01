"""fixer3 2026-11-13: add the m34 rebuild brief for egoinfinity__Video_51e5b95167c5 (stool) to briefs.json (run on l4k)."""
import json, shutil, sys, time
from pathlib import Path
M = Path.home() / "rss/m34"; BJ = M / "briefs.json"
SEAT_RULE = (M / "seat_rule.txt").read_text()
TASK = "Bolt the two crossed leg frames together, fasten them beneath the white stool seat using all four spacers and screws, tighten the centre nut with the wrench, and place the stool upright on the desk."
CHECKS = """- center_bolt_thread == seated (the centre bolt through BOTH leg frames, seated)
- center_nut_thread == seated (the centre nut on the bolt, on the far side of the frames)
- seat_thread_1 .. seat_thread_4 == seated (four seat screws through the frames, with the spacers, into the seat)
- cross_frame_clamp == snapped (the two leg frames held crossed)
- seat_frame_clamp == snapped (the crossed frames held under the seat)
- height(seat) > 1.1 m (the finished stool stands upright on the desk, seat on top; desk top z = 0.75)"""
core = f"""PREVIOUS ATTEMPTS (benchmark rebuild, user-approved 2026-11-13). This clip is benchmark scene
egoinfinity__Video_51e5b95167c5 (a white IKEA MARIUS-type stool: round seat, two U-shaped tubular steel leg frames).
Its earlier RSS twin failed Isaac Level 1 as SCENE DEFECT: the goal (assembled, standing stool) could not exist.
You build it fresh as an RSS twin. The scene ID stays the same: this is the SAME task.

THE TASK (keep it exactly; task.json "instruction" must be this sentence, unchanged):
{TASK}

Success checks of the earlier build (ALL must be in task.json as measured checks; only trivial threshold tweaks allowed):
{CHECKS}

WHY THE EARLIER BUILD WAS REJECTED (do not repeat any of these):
1. cross_frame_clamp rotated frame_b 90 deg about frame_a's HORIZONTAL axis (the bolt axis), so in the goal frame_b's
   legs stuck out sideways and its top rail ran vertically through the seat disc. The welds broke and the stool fell.
2. The centre bolt (27 mm) was too short for the two 21 mm tubes it has to pass through, and the frame tubes had no
   holes in their colliders, so a bolt through them could only interpenetrate.
3. center_nut's mated pose was buried 1.5 mm inside frame_a's tube (filtered only against the bolt), which broke
   the bolt's seated weld.

THE CROSS-FRAME GEOMETRY (required; check it in your own scene before finishing):
- In the finished stool, frame_b is frame_a turned 90 deg about the VERTICAL axis of the stool (the axis through the
  seat centre). The two top rails cross at the seat centre, STACKED (one directly on the other, touching or with
  < 1 mm gap), not side by side and not intersecting.
- All four legs are the SAME effective length: all four feet touch the desk at once when the stool stands. Real
  frames achieve this with their bends; if the two frames share one shape, the lower frame's legs must be shorter by
  the rail stacking height (or give each frame its own asset). The stool must stand on four feet, not rock.
- The centre bolt passes VERTICALLY through matching holes in both crossed rails at the crossing. Each rail's
  collider has a real hole there (e.g. the rail hull split around it) with hole diameter > bolt diameter
  (at least 0.5 mm clearance). The bolt is long enough to pass through both rails and leave thread for the nut.
- The centre nut is seated on the bolt on the FAR side of the frames from the bolt head (below the lower rail when
  the stool stands, i.e. away from the seat), clear of every tube by >= 1 mm.
- The seat sits on the crossed rails (with the spacers where the clip shows them); the four seat screws pass through
  holes in the rails/spacers into the seat, each hole wider than its screw.

MECHANISMS (all modelled; user rule: model EVERY mechanism the task needs; no voter-only or dropped checks):
- center_bolt_thread: rss.screw (centre bolt into the crossed frames), built loose with `mated` = its seated pose.
- center_nut_thread: rss.screw (nut onto the bolt), built loose with `mated` = its seated pose.
- seat_thread_1..4: rss.screw (seat screws), built loose with `mated` = their seated poses.
- cross_frame_clamp: rss.snap frame_a/frame_b with `mated` = the crossed pose above (90 deg about the stool's
  vertical axis), built separate.
- seat_frame_clamp: rss.snap seat/frame_a, built separate.
Thread friction / crack torques as the earlier build (crack ~0.3-0.8 N m); no break_force shrunk to hide a clash.

{SEAT_RULE}
Applied here: put the WHOLE assembled stool in its goal state (all six screws seated, both snaps snapped, stool
upright on the desk, nothing held), let it settle 1.5 s, and confirm every mechanism still reads seated/snapped, no
weld breaks and nothing moves. Every mated part must clear every collider it is not filtered against by >= 0.5 mm.

The start state is the clip's: frames, seat, spacers, screws, bolt, nut and tools loose on the desk (the seat can lie
upside down for assembly, as in the clip). Every check must be false at the start.
{{WINDOW_NOTE}}"""
b = json.loads(BJ.read_text())
shutil.copy(BJ, BJ.with_name(f"briefs.json.bak_fixer3_stool_{time.strftime('%H%M')}"))
b["Video_51e5b95167c5"] = {"frozen_scene_id": "egoinfinity__Video_51e5b95167c5", "pkg": None, "kind": "snap",
    "task": TASK, "source": "00_READY/single_arm_workflows-2026-10-13/B_partial/screwing_fastening/holoassist/z152-aug-25-22-marius_assemble/Export_py/Video_pitchshift.mp4",
    "window_s": [4.75, 85.25], "added_by": "fixer3 m34 route (coordinator-approved) 2026-11-13", "brief_core": core}
BJ.write_text(json.dumps(b, indent=1, ensure_ascii=False)); print("briefs", len(b), "brief chars", len(core))

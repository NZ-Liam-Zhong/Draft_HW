"""soft10 batch 2026-11-13 (coordinator add): m34 rebuild brief for egoinfinity__GX011417_5238ab1466f4 (run on l4k)."""
import json, shutil, time
from pathlib import Path
M = Path.home() / "rss/m34"; BJ = M / "briefs.json"
SEAT_RULE = (M / "seat_rule.txt").read_text()
TASK = "Flip the black roller unit upright, tuck the LED module's battery and wires into its central slot, and seat the display board on the housing."
CHECKS = """- upright(roller_unit_1) >= 0.95 (hold 1 s)
- mechanism_state(display_mount) == snapped (the display board seated on the housing)
- containment(led_module_1_battery, module_bay) >= 0.95
- containment(led_module_1_wires_comp, module_bay) >= 0.6
- containment(led_module_1_return_wire, module_bay) >= 0.6
(module_bay: a region in roller_unit_1's frame over the central slot; holds_at_start false on every check)"""
core = f"""PREVIOUS ATTEMPTS (benchmark rebuild, coordinator/user-approved 2026-11-13). This clip is benchmark scene
egoinfinity__GX011417_5238ab1466f4 (eval_3): an LED display module (a small circuit board with a pouch battery on two
flexible leads, red and black) is installed in an upside-down black roller unit on a conveyor.
Its earlier RSS twin failed Isaac Level 1 as SCENE DEFECT: with the display board snapped at its mated pose, its leads
cannot reach module_bay, so the goal state cannot exist, and Level 1 blows up. You build it fresh as an RSS twin.
The scene ID stays the same: this is the SAME task.

THE TASK (keep it exactly; task.json "instruction" must be this sentence, unchanged):
{TASK}

Success checks of the earlier build (ALL must be in task.json as measured checks; only trivial threshold tweaks allowed;
no check dropped, none voter-only):
{CHECKS}

WHY THE EARLIER BUILD WAS REJECTED (do not repeat it):
- Each lead was a straight rss.rod only 23.5 mm long (7 nodes), soldered (`attach`) from the board to the battery.
  The board snaps ON TOP of the housing (mated z = +16.8 mm in the housing frame) while the battery and leads must sit
  DOWN in the central slot (module_bay z -15 .. +12 mm). 23.5 mm cannot span that, so in the goal state the leads are
  stretched past their length: the solder rows / snap fight, the battery cannot be in the bay, and the simulation blows up.

THE LEAD GEOMETRY (required; check it in your own scene before finishing):
- Measure the real leads from the clip (the worker untangles them and tucks them into the slot: they are visibly
  long, loose wires). They MUST be long enough that, with the board snapped at `mated` and the battery resting inside
  module_bay, each lead runs from its solder point on the board to the battery with slack (path length >= 1.3x the
  straight distance in that goal state) and >= 60% of its length lies inside module_bay.
- Keep the leads real flexible `rss.rod`s soldered with `attach=(("start", <board>), ("end", <battery>))`, never rigid,
  never fixed to the world. Longer leads need more nodes (segment length about 4-6 mm). The earlier build found curved
  leads unstable; author the longer leads in a relaxed, low-curvature lay (e.g. a gentle loop or S lying flat beside the
  module at the start), with nodes clear of each other and of every collider by >= 0.5 mm, and keep the same solver
  routing the earlier build used for rods with rigid parts (rods with the parts on MuJoCo; no vbd split).
- The snap `display_mount` (rss.snap roller_unit_1/frame -> led_module_1, ~6 N, built separate with `mated` = the
  board's seated pose on the housing) stays; fix the mated pose only if the clip shows it differently.

{SEAT_RULE}
Applied here: put the WHOLE goal state together (housing upright, board snapped at `mated`, battery inside module_bay,
both leads routed into the bay with slack, nothing held), let it settle 1.5 s, and confirm display_mount still reads
snapped, no solder row or weld breaks, nothing flies off, and all five checks hold. Run the Isaac try script before
you finish: delivery runs Level 1 in Isaac and the earlier build blew up there.

Keep the rest of the scene as the clip shows (spare module tray, background units, conveyor); the spare modules'
leads may stay short and straight if they are not part of the task, but they must be stable at rest.
{{WINDOW_NOTE}}"""
b = json.loads(BJ.read_text())
shutil.copy(BJ, BJ.with_name(f"briefs.json.bak_soft10_gx1417_{time.strftime('%H%M')}"))
b["GX011417_5238ab1466f4"] = {"frozen_scene_id": "egoinfinity__GX011417_5238ab1466f4", "pkg": None, "kind": "soft",
    "task": TASK, "source": "Finished_Scenes/sim_ready/GX011417_5238ab1466f4/source/GX011417.MP4",
    "window_s": [0.0, 5.25], "added_by": "soft10 rebuild-prep, coordinator add 2026-11-13 (lead geometry, pre-approved)",
    "brief_core": core}
BJ.write_text(json.dumps(b, indent=1, ensure_ascii=False)); print("briefs", len(b), "brief chars", len(core))

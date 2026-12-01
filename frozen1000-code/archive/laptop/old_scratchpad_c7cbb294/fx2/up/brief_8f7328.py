import json, shutil, datetime
from pathlib import Path
F = Path.home() / "rss/m34/briefs.json"
shutil.copy(F, str(F) + ".bak_fixer2_8f7328")
b = json.loads(F.read_text())
bid = "8f7328cba3934a8886fc5e409afa8a2a"
task = "Take an empty plastic jar from the stack, remove its lid, fill the jar upright with ink cartridges from the desk pile one by one with blue tips facing up, and close the jar with the lid."
core = f"""PREVIOUS ATTEMPTS (benchmark rebuild, user-approved E-triage route (c), 2026-11-13). This clip is benchmark scene {bid}. It was built
before by the older EgoInfinity packager; that package does not model the mechanism its task operates (the lid fitted on the
jar), so the task could not be tested in simulation. You build it fresh as an RSS twin. The scene ID stays the same: this is the SAME task.

THE TASK (keep it exactly; task.json "instruction" must be this sentence, unchanged):
{task}

Original success conditions (ALL must be in task.json as measured checks; only trivial threshold tweaks allowed):
- The plastic_jar is standing upright on the desk.
- All 55 ink_cartridges are packed inside the plastic_jar in an upright orientation with blue tips facing up.
- The jar_lid is securely fitted onto the top opening of the plastic_jar.

Original failure conditions:
- Fewer than 55 ink_cartridges are inside the plastic_jar at the end of the rollout.
- Any ink_cartridges inside the plastic_jar are inverted (blue tips facing down) or lying flat.
- ink_cartridges are placed into another container on the desk instead of the target plastic_jar.
- The jar_lid is not attached to the top of the plastic_jar.
- The plastic_jar, jar_lid, or required ink_cartridges are knocked off the desk.

What the person does (original stages):
- Take the empty plastic_jar from the stack, remove its jar_lid and set the lid on the desk (00:05-00:09).
- Pick up ink_cartridges one at a time from the desk pile and insert them upright, blue tips up, into the jar until it is full (00:10-02:38).
- Press the jar_lid onto the top of the filled jar and leave the closed jar upright on the desk.

MECHANISM REQUIRED (user rule 2026-11-12: model EVERY mechanism the task needs; no voter-only or dropped checks):
- The slip-on lid fitting onto the jar rim is a real mechanism: an `rss.snap(name, a=<jar body>, b=<lid body>, break_force=<N>,
  mated=<lid seated on the rim in the jar frame>)` (or `rss.screw` if the clip shows the lid is threaded). The lid starts ON the
  jar (snapped) on the jar in the stack, as in the first frame, and must be removable (pull past break_force) and re-fittable.
- task.json success MUST contain `{{"measure": "mechanism_state", "args": {{"a": "<lid snap name>"}}, "op": "==", "value": "snapped"}}`,
  plus measured checks for the rest: jar upright on the desk; each required cartridge inside the jar AND upright with its blue
  tip up (a per-cartridge orientation check: its tip-end axis within a few degrees of world up); none off the desk.
  The 55 cartridges are separate rigid bodies (the pile on the desk); if 55 is not physically feasible in the time budget,
  say so in REPORT.md and stop: do NOT reduce the count yourself.
- holds_at_start must be set on every check (the start must NOT already satisfy the task).
SEATING RULE: in its mated pose the lid must clear every collider of the jar by >= 1 mm except where it rests on the rim, and the
snapped lid must stay snapped through a 1 s settle with nothing holding it (Isaac delivery runs the same check).

Objects in the original task definition (build each as it really is; you may add what the clip shows):
- plastic_jar: clear cylindrical plastic jar with a blue cartoon label and open interior cavity (rigid, dynamic)
- jar_lid: clear circular slip-on plastic lid with a downward perimeter skirt (inner radius 32.5 mm) (rigid, dynamic)
- desk: light wooden work table (0.98 m x 0.44 m top at z=0.72 m) with black metal legs (static)
- ink_cartridge_001..055: fountain pen ink cartridges, length 50 mm, diameter 6.4 mm, black body with blue tip (rigid, dynamic)
- the stack of other jars and the cartridge pile as the clip shows them.
{{WINDOW_NOTE}}"""
b[bid] = {"frozen_scene_id": f"eval_4__{bid}", "pkg": None, "kind": "snap", "task": task,
          "source": "00_READY/single_arm_workflows-2026-10-13/B_partial/packaging_bagging_sealing/openaoe/raw_019febbd-5881-4cd3-a480-4e47d78ad1c5_seg_1/raw_video.mp4",
          "window_s": [4.5, 171.0], "brief_core": core, "added_by": "fixer2 E-triage route c " + datetime.datetime.utcnow().isoformat(timespec="minutes")}
F.write_text(json.dumps(b, indent=1, ensure_ascii=False)); print("brief added", len(b))

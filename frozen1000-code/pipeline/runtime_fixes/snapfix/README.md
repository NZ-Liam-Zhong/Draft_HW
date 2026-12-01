# snapfix: snap / join / plug welds as force-capped holds (CANDIDATE, NOT DEPLOYED)

Status (2026-11-30): **candidate pending a measured deploy.** Not on the fleet. The user's condition (2026-11-29 22:58Z):
deploy only if a measured run shows the affected scenes are good (l2op dev-overlay measurement run on the affected
non-robust scenes + 40 controls), then deploy window W7 (gates, goldens re-record, tag).

- `snap_hold_fix.patch` md5 **ef427c4374a7ad83247b2f8bb87a1f50** (ef427c43). Unified diff against the live graders:
  `doab_eval.py` 679a827c, `level1.py` 41aaeebb, `level2/level2.py` 5d4c0e66, `level2/mech_runtime.py` bb413d1f, plus new `snap_hold.py`.
  Checked 2026-11-30: applies cleanly to `isaac_doab/` in this repo (`patch -p1`) and yields exactly `patch/new/*` + `patch/snap_hold.py`.
- `patch/snap_hold.py` (1350fd5d, v1.1.0): load-time, in-memory conversion of breakForce FixedJoint welds to D6 holds driven to the
  mated pose, force-capped at the rated strength (root cause: PhysX tests breakForce per step as impulse/dt, so a 0.2 mm landing
  breaks an 18 N snap). Also passive-joint Coulomb friction. The released scene.usda is not edited.
- `patch/new/`: the four patched files (doab_eval 3d6aeb4b, level1 14c32a5d, level2 4ab4f05f, mech_runtime 44a75d79).
- `dbg_routine.py`: the debug routine used for the root cause.
- `affected_snap_welds.tsv`: per-scene count of breakForce welds / screws / friction joints (scenes the fix touches).
- Bucket copy of the patch: `gs://rss-frozen1000-sync/scratch/snapfix/`.

The engaged-tool rule for the screwdriver step (`../../dev_tools/tool_use/`) is being stacked on top of this patch.

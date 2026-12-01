# Handoff from fixer3d: case-in-bag goals for 45867f5c and 6899141a (2026-11-14)

## Setup
- **Work dir:** rss-fix-l4g:~/rss/fixes3d/<sid>/
  - out_isaac/ is the NAS-released bundle. Its md5 matches the NAS copy.
  - twin/ is the NAS twin.
  - l1_ref/ is the last doability run, including DOABILITY_L1.md and the agent's own goal scripts.
- **Evaluator:** Release N (doab_eval 7bc4ab57 / level1 9df9422c).
- **Tools on l4g ~/rss/fixes3d/:**
  - `l1x3.sh SID GOALDIR TAG` runs measure_start, then L1 three times, on out_isaac with GOALDIR/goal.json. It writes SID/TAG/{start,l1_1..3} and prints one summary line per run.
  - `qrun.sh LIST`: a sequential queue of "SID GOALDIR TAG" lines. Run one Isaac job at a time on l4g, launched with setsid nohup. Each L1 run takes about a minute.
  - `make_pillow.py CFG`: a general version of the 00be8c5b pillow goal.
    - Each bag's own start mesh is mapped, with lengths preserved, into a pillow around its closed case. The goal sets deformable_points per bag in the world frame and moves the case and ring to the pocket centre.
    - cfg keys are documented in the script header. See 45867f5c/g3/cfg.json for an example.
    - The case origin is the case BOTTOM. Hinge 0 = closed in both scenes.

## Findings so far
- **00be8c5b (reference, left as is):** the original 00:37Z make_goal.py gives 15/15 checks in 3 of 3 runs. It is held back only by seal-strip motion, which the evaluator is fixing.
  - Its profile, all relative to the case: bottom film 2.0 mm below the case, which sits 2.8 mm above the floor; top film 2.5 mm over the lid; walls 3 mm.
  - The MOUTH/strip zone (f=0) stays at the case's mid-height, offset by its start layer separation.
  - Lowering the mouth zone toward the floor, by any amount, ejects the cases. Do not lower it.
- **45867f5c:**
  - Bag mesh: 262 vertices, top = 0-130. Bag 74 mm in x by 91 mm in y.
  - The mouth and seal strips are at +y, near local y 0.08. The sewn end is at -y.
  - Pocket: local y 0.007-0.077, case-centre local (0.037, 0.042).
  - Case 42x42x11.8 mm, centred on its origin in xy. Floor 0.7544.
  - My g3 run (mouth at floor, the WRONG choice per 00be8c5b) scored 12/15 three times. All cases ended up on top of the film, 22 mm toward the sewn end; the bags held their shape.
  - **Next:** rebuild g3 with the mouth zone at mid-height. In make_pillow.py, change the f=0 term to `ZMID + (z - zm)` as 00be8c5b's make_goal.py does, with zm = the bag's start mean z. Keep the 00be8c5b gaps.
- **6899141a:**
  - Not run by me.
  - Bags have 642 vertices, top film = first 340 (a 20x17 grid). make_pillow's n_top must be 340, not len//2.
  - l1_ref/doability/make_goal2.py and DOABILITY_L1.md list 4 earlier attempts. They failed on the wrong top/bottom split, the film too close to the floor or the case, and cases being expelled.
  - Use the 00be8c5b gaps and a mid-height mouth.

## Staging when 3/3 stable
- Stage with VERIFY: scene_usda_md5 of out_isaac, base_twin_scene_sha256, goal_used.json plus the bag npy files.
- Write FIX.md recording the layout tweaks.
- Write the status row under flock.
- The rows were re-claimed by fixer3d in frozen1000_fix_queue.csv (appended SUPERSEDES rows). Append your own claim.
- Check whether fixes_staged/<sid> already exists before writing. There is no bucket versioning.

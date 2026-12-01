# egoinfinity__GX011112_7a6367ded0f4: tri4, 2026-11-15 (L1 triage pass 3). Twin fix + goal.

Task: tape the carton bottom, pack two hardware bags into it, tape the top shut. Checks (6): both bags in shipping_interior, 4 adhesion snaps snapped.

## Defect (L1 agent 11-14, SCENE DEFECT; reproduced)
1. Top seam: the top_tape_backing was mated on the top flaps with identity rotation (mated=(0,+-.06,-.0027, 0,0,0,1)). The top flaps' +z points INTO the carton,
   so the backing's laminated packing-tape sheet (rss.stick on the backing's +z side, 1.55 mm off its centre) sat 0.85 mm INSIDE the 4 mm top flap in every mated pose.
   PhysX broke both top snaps. The bottom seam is built correctly (the bottom flaps' +z points out, so its sheet faces out).
2. Bottom seam: with the sealed carton standing upright, the 1.2 mm bottom backing is the strip the loaded carton rests on, and PhysX breaks both bottom snap joints
   (limits 384 N / 14.4 Nm = 12 N / 0.45 Nm x32, the exporter's articulation-link scaling). See "Physics item" below.

## Change (twin/scene.py only; 1 line + comment)
Top adhesion snaps mated turned 180 deg about x: mated=(0, dy, -.0027, 1, 0, 0, 0). The tape goes on with its sheet facing OUT on both seams, as on a real carton.
Position, tolerances, break force/torque, materials, checks: unchanged. Start state unchanged (snaps start 'separate').

## Goal (goal_used.json 499aafc6, built by mk_goalA.py + mk_goalB.py, analytic poses, no .npy)
Goal A = the L1 agent's full-task goal (carton upright, bags in, 4 snaps snapped) with the top backing + sheet turned to the new mate.
Goal B (used) = goal A set down ON ITS SIDE (rotated 90 deg about world x, back wall on the floor, 0.5 mm clear); both bags lie flat on the inside of that wall.
The task and checks don't say which way up the sealed carton stands. On its side, neither taped seam carries the carton's weight.

## Test (pool job l1_gx1112, my own export of the fixed twin with the pinned film pipe filmtk 6355aa7e, scene.usda 94612b24; live graders level1 91b54a6f / doab_eval f4912395)
- Goal A x2: 4/6, stable. Top snaps hold (0.0 mm / 0.0 deg). Both bottom snaps break (joint_breaks) with the carton standing on the bottom backing.
- Goal B x2: 6/6 PASS, stable, no joint breaks; bags 1.0 / 1.0; worst motion 0.04 mm.
The release export and its L1 are made by the film kit (KIT_POOL=1) on this staging.

## Physics item (reported to the coordinator, not changed here)
An upright sealed carton resting on its 6 g taped bottom backing breaks both bottom snap joints in PhysX, with mated error 0.5 mm and limits 384 N.
A real taped carton can stand on its tape, so this is a solver/exporter item (light body welded to 2 articulation links + floor contact), not a scene item.

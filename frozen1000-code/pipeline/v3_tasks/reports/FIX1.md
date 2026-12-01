# FIX1 (v3 task fixes, round 1)

Edited in place: rewrite/v3/<sid>/task.json (251 files changed vs rewrite/v3_pre_fix1/). Log: rewrite/FIX1.tsv (393 lines; neg-control part also in FIX1_neg_only.tsv, args in FIX1_args_A/B.tsv, no-core in FIX1_nocore.tsv).

**UPLOAD NOT DONE**: gsutil/gcloud auth expired (ReauthUnattendedError, needs an interactive login). After re-auth run `rewrite/FIX1_upload.sh` (list: FIX1_changed_sids.txt, 3 parallel, process_count 1). FIX1_DONE was NOT created for that reason.

## Counts

| cause | scenes | result |
|---|---|---|
| NEG-CONTROL HIT | 195 | 184 now have no CORE check passing at the start; 11 NO_DISCRIMINATING_CORE |
| UNMEASURABLE CORE (checked list: 61 with an unmeasurable error) | 61 | all args fixed (A 31, B 30); 4+1 flagged NEEDS_NAME |
| NO CORE | 23 empty after fix | 9 given a CORE check by the helper were reverted (history/round trip = PROCESS), so all stay NO_CORE |

Log class counts (FIX1.tsv rows): i (preserved/true at start -> DETAIL) 127; iii (round trip -> PROCESS) 145; ii (tightened) 1; args 82; NO_DISCRIMINATING_CORE 11; nocore-revert 11.

Class ii is rare: start vs goal values from the triage summaries showed that almost every check that passed at the start also passed, with the same value, at the goal (nothing to tighten between). Only openaoe 019fe069 t0101 small_circuit_board distance >= 0.05 -> 0.1353 (start 0.068, goal 0.203).

## NO_DISCRIMINATING_CORE (11; every CORE passes at the start and at the goal; kept as CORE, unchanged)

- caryx__EM1-0405
- egoinfinity__GX011145_1fdd67b368b4
- egoinfinity__GX020815_e2f47be53cf4
- egoinfinity__Video_09d957aefeb4
- openaoe__raw_019fd64d-bc79-4452-84d7-66d93bf6d379_seg_4
- openaoe__raw_019fe07a-0056-4e19-9f87-2d690a283421_seg_4
- openaoe__raw_019fe9be-e888-441d-9d6e-f2a27ec3f194_seg_2__t0054
- openaoe__raw_019febf0-86f9-4d80-b128-f85fb846a77f_seg_1__t0000
- openaoe__raw_019ff5b7-8420-4dd4-81e6-c162f4455224_seg_2
- openaoe__raw_019ffb05-efde-4423-83b2-4f0d5cf39cb2_seg_1__t0000
- openaoe__raw_165056_seg_3

## NO_CORE (23 scenes, zero CORE checks; candidates for "Ready with limitation: nothing core to grade" or not ready)

- caryx__EM1-0306: lift-and-return round trip (history -> PROCESS)
- caryx__EM1-0334: lift + put beside (9 mm margin, history)
- caryx__EM1-0770: lid on/off round trip
- caryx__EM1-0778: screw lid on/off round trip
- caryx__EM1-0785: screw lid on/off round trip
- caryx__EM1-0796: lid off/on round trip
- egoinfinity__45889e3c4f184b02a632ef3b4188d586: power/machining unmodelled
- egoinfinity__GX011063_16f57b0b922d: power/machining unmodelled
- egoinfinity__GX011127_cac55dfd2113: end==start (hang-back); no hung_on measure
- egoinfinity__GX011187_3a3f68cfc2e6: board unfold/fold round trip
- egoinfinity__GX015697_8fe147ec2de3: flap fold unmodelled
- egoinfinity__GX020817_9579b9b8607c: piping/wipe unmodelled
- egoinfinity__raw_2cfc8bb3043a: tape tear/flap fold
- openaoe__raw_019fd53a-7188-42a5-b58d-d98a5f08594b_seg_1__t0201: battery lift/reseat round trip
- openaoe__raw_019fd698-bdf7-4fcd-85e1-df3fc2f4b7bf_seg_3__t0139: film peel only
- openaoe__raw_019fe16c-3198-4636-9252-fb969e692a2f_seg_1__t0128: open/inspect only
- openaoe__raw_019fe71c-3f9c-401f-9d1d-a0f5d75daec6_seg_2__t0270: test-fit, inspect only
- openaoe__raw_019feeb8-5ac4-4bd5-bd56-128096b1d31c_seg_4: keycap press/pull round trip
- openaoe__raw_019ff185-3656-4f8a-984e-3c1a16f347f4_seg_1__t0000: wipe/unfold/lift only
- openaoe__raw_019ff3d6-d804-40b4-a923-9a79736ffbd7_seg_4__t0125: wipe/lift-rotate only (already 0 CORE in v3 before the fixes; it was missing from the 22 triage count)
- openaoe__raw_019ff587-6976-441c-84f0-a190ddad8ae4_seg_2__t0175: wipe/pick-up only
- openaoe__raw_019ff587-6976-441c-84f0-a190ddad8ae4_seg_3__t0000: wipe/cloth fold
- reka__629b69c2-e80f-4a54-b5f3-bf68a4bf8be3__t0037: scraping/file contact only

## Needs human / caveats

- NEEDS_NAME left in CORE: openaoe 019ff440 (corner screws not modelled as bodies); flagged in FIX1_args_B: 019fd608 (bottom fasteners mechanism missing), 019ff06f (ribbon connector), reka__71471c9a (stamped parts anonymous).
- egoinfinity 94b357... (organizer_2 side_of right of base_panel_1) may pass at the start (helper note); other CORE checks fail at start so the scene is still discriminating, but neg-control may flag it.
- Several rewritten count checks lose one-to-one pairing (any-of containers); 36c262/449cf/4e47f have only a snap-state count CORE (no mated-pose geometry, rule e).
- egoinfinity GX011164: triage neg index list was stale (task had changed); current task has one CORE containment, failing at start (0.0) - no edit.
- No new checks were run in the grader; arg validity was only checked against MEASURE_ARGS.

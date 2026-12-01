# Rubric v2 trial on 50 random VALID scenes

The sample is `random.seed(20261121); random.sample(valid_rows, 50)` over the 995 `l1_verdict == VALID` rows of `Usable_Scenes_1278/L1_STATUS.csv`, in file order. The sid list is in `sample50.txt`. This was a read-only pass, with no simulation.

Checks were read from three places:
- `twin/task.json` (41 scenes);
- `doab/task_rss.json` (6 eval packages);
- the run-time-converted checks in each scene's `doab_out/start/measure_start.json` (3 eval packages). Three native eval packages have no stored checks, so they were classified from their `task_definition.json` predicates.

There is one row per check, plus one row per missing check, in `trial50.tsv` (523 rows). Rule numbers below refer to `RUBRIC_v2.md`.

**Start-state evidence for the negative control (requirement #5).** Each check is matched exactly (measure + args + op + value) against the existing start runs.
- **37 scenes** were matched against stored start runs: `measure_start.json` in `gs://rss-frozen1000-sync/from_gcp/doability_level1/*/…/start/` and `fixes_staged/*/results/*/start/`.
- **3 native packages** use the `gates/source_initial-evidence.json` proofs.
- **10 scenes** use the released `isaac/manifest.json` start poses and mechanism states, or the start values the scene notes report as measured.
- **No scene stayed fully UNKNOWN.** One scene (41) has region-target distances that could not be computed statically. Its CORE mechanism check fails at the start, so the scene still fails at the start overall.

## Summary (50 scenes, 498 existing checks)

| Outcome under the rubric | Scenes |
|---|---|
| Unchanged (only "at rest" / "released" fold into the generic settle rule) | **3** (5, 19, 33) |
| Only loosened (tolerances relaxed and/or checks moved to DETAIL/PROCESS; every named outcome already has a truthful CORE check) | **28** (5 of these, 15 20 30 39 48, also reject valid solutions until the grader counts interchangeable items) |
| Gains a CORE check that existing measures can express (a re-run of L1 is needed; the scene may flip to NOT_VALID) | **12** (1, 8, 21, 22, 23, 25, 28, 29, 31, 36, 37, 50) |
| CORE outcome missing or not truthfully measured: needs twin or grader capability, so the scene goes **PROVISIONAL** | **7** (4, 7, 9, 13, 34, 45, 46) |
| Negative control: CORE conjunction already true at the start | **0** |
| Negative control: a named outcome is already true at the start, so only its history shows it (FLAG-N, moved to PROCESS) | **4** (16, 21, 31, 41) |
| Negative control: a CORE change-check starts within 25% or 2 cm of passing (FLAG-N weak) | **4** (6, 23, 29, 44) |
| Valid solutions are rejected: interchangeable items are named, or one slot/socket/pose is pinned (FLAG-W, fixable in the grader) | **11** (1, 9, 13, 15, 20, 23, 30, 37, 39, 46, 48) |

Check-level results:
- Of the 498 existing checks, 312 stay CORE: 190 unchanged and 122 with a meaning-based tolerance change, mostly loosening.
- 167 leave the gate: 163 become DETAIL and 4 are duplicates. 12 more fold into the settle rule and 7 become PROCESS.
- 2 CORE checks return from Level 2 to Level 1 (scene 34).
- 19 CORE checks are added, in 18 scenes.

**About 35% of today's gating checks measure the video's details or process, not the outcome.** Meanwhile **19 of 50 scenes (38%)** lack a truthful CORE check for an outcome the instruction names. The rubric makes the gate both looser and stricter.

## Most common patterns
1. **Named outcomes with no check (18 scenes).** Checks were written from the video's `final_state` or what was easy to measure, not clause by clause from the instruction. Examples:
   - "upright" (1), "face-up" (50);
   - "next to the dustpan" (8), "on the work mat" (21);
   - "close the cassette/drawer" (22, 31), "move the cloth aside" (29);
   - "retrieve the fourth screw" (37), "strings at the top" (23);
   - "around the wrist" (28: the snap fires even when the loop is off the wrist);
   - "seal" (4, 7), "roll closed" (9), "stamp" (34), "wipe" (45), "clip onto the card" (46).
2. **Video specifics gated as if they were the outcome (the main source of over-strictness).** Examples:
   - exact slots or pockets (1, 15), fixed destination footprints (24, 42, 47);
   - separation distances taken from the final frame (42 at 0.4 m, 47, 49 at 0.14 m);
   - "front cover remains OPEN" (31: a policy that closes the cover fails);
   - tilt limits of 5° (native `convert_eval` uses cos 0.99619 in 3, 10, 14, 18), 15° (13, 17) or 0.97 (11);
   - row alignment (13, 17);
   - preservation of untouched objects (8, 11, 13, 27, 40, 48).
3. **Interchangeable items named, or a single valid pose pinned (11 scenes).** Tins (20), cartons (15), domes (30), screws (37), fasteners (39) and spools (13) are pinned to specific slots. So are the "next batch" clasps (9), the blank card (46) and the "third outlet" for "an open socket" (48). Several scene notes say "an evaluator supporting permutations should accept…", but the grader has no permutation support.
4. **Direction words reduced to distances (3 scenes).** "Right of the phone" (25), "slide left" (29: starts 6 mm from passing, with no direction checked) and "left of the strip" (36) are each checked only as "distance ≥ x" in any direction.
5. **End state equals start state.** Wake-then-sleep (16, 31), "tighten the existing screw" (41) and "fold the band" that starts folded (21). The checks pass at the start, so only PROCESS can measure them. Grader versions also disagree: the same printer-sleep check reads `pass` at the start in three runs and `pending` in the newest, and in scene 31's current run it reads `pass` at the start (requirement #6(d)).
6. **Closures the twin cannot do.**
   - Loaded-bag seals were removed (4, 7). The notes say "MUST NOT be used alone", yet both scenes are VALID.
   - The bag roll has no metric (9).
   - Ink and wipe coverage are not modelled. The fallback checks grade a transient hand-held pose (45) or proximity within 55 mm (46).
7. **Silent threshold semantics (requirement #6(e)).** Rigid containment is graded by origin point only (0 or 1). So 58 checks in 8 scenes that write 0.95, 0.98 or 0.99 are really "origin inside". Scene 15's notes say "full-box containment is intended (not centroid-only)", but the grader does not do that.
8. **Stale "do not accept" notes on VALID scenes.** Examples:
   - 9: "VALIDATION FAILED: clasp moved 9.4 m";
   - 47: "rest gate fails (bag 11.4 mm), unresolved bug";
   - 23: "not stability-qualified";
   - 21: "Isaac runtime/rest unverified".
   
   These are exactly the rollout physics-ready criterion. Either the notes are stale or the scenes are not ready.

## Category-level fixes (these remove whole classes, instead of per-scene nudges)
1. **Task generator: check every instruction clause.** Parse the instruction into clauses. Each clause gets a typed CORE check from a fixed template: inside, on, left/right-of, closed, sealed, upright, plugged, seated, encircles, count. Clauses taken from the video's `final_state` but absent from the instruction default to DETAIL. A lint rejects any clause with no check. This fixes pattern 1 (19 scenes) and most of pattern 2.
2. **Grader: count interchangeable items instead of naming them.** Add `count(group, in=region|slot set) >= k` and a bipartite matching for items to slots, sockets or holes. Add "any open outlet" sets for plug mechanisms. This removes pattern 3 (11 scenes) without touching the twins.
3. **Grader: relational direction measure.** Add `side_of(a, ref, dir="left|right|front|behind", frame=view)` as a half-plane test. Add `apart(a, b)` (not touching) and `outside(a, container)`. These replace the distance proxies (patterns 2 and 4).
4. **One tolerance table, not per-scene numbers.** Upright = 25°. Soft body in region = centroid + 0.8 vertices. On = support + 50% footprint. Revolute closure = 5–10°. Put these in `convert_eval` and the RSS task template, and stop the 5°/15°/0.97 defaults (pattern 2).
5. **Negative-control gate in the release pipeline.** `measure_start` and a robot-idle run are required artifacts for every scene. Fail the release when any CORE change-clause passes at the start, or starts within 25% or 2 cm of passing. Author `holds_at_start` values are not evidence. Make history args read `pending` in every grader version (patterns 5 and 6(d)).
6. **Grader strictness.** Extend the unknown-args guard to every measure. Reject a fractional threshold on a rigid origin test unless `mode` is given. Refuse a `closed`/`sealed` CORE check that lacks a paired geometry check (pattern 7, requirement #6).
7. **Twin capability backlog, tracked as PROVISIONAL rather than dropped.**
   - Seals that hold loaded bags (4, 7 and the earlier bag scenes).
   - A bag roll/fold-closed metric (9).
   - Accumulator states a goal can set: per-card stamped (34), wipe coverage (45).
   - A clip-on-paper attachment (46).
   
   Each fix unblocks a family of scenes, not one.
8. **Release status must read the scene's own blocking notes.** Notes containing "MUST NOT", "VALIDATION FAILED" or "INCOMPLETE" should block VALID or force a re-check (pattern 8).

## Per-scene results
C/D/P/S are the CORE (kept + added) / DETAIL (including duplicates) / PROCESS / SETTLE counts. The flag codes are U, W, T, S and N, as defined in RUBRIC_v2.md. The full per-check detail is in `trial50.tsv`.

| # | Scene | Result | Checks C/D/P/S | Flags | Negative control | Note |
|---|---|---|---|---|---|---|
| 1 | eval:raw_343c4d385157 | gains CORE | 3+1/1/0/0 | S W | PASS (measured: all 4 false at start) | Parts in bin: CORE kept but the box is a +-13x33 mm pocket at the bin origin (pose replication, FLAG-W); 'upright' named in the instruction is unchecked. |
| 2 | egoi:Video_9d2bba046225 | loosened only | 19+0/1/0/0 |  | PASS (measured) | Disassembly: screws loose + clamps separate + parts on desk are CORE; frame distance is a second check of 'separated'. |
| 3 | eval:bbd1e0eb94ea4e59b30ba8752 | loosened only | 2+0/3/0/0 |  | PASS (native source_initial: OnTop false, hull gap 14.5 mm) | Bottle upright on plate (native eval, checks converted at run time). |
| 4 | egoi:26d5f0149cbb4564b69b18913 | PROVISIONAL | 4+1/1/0/0 | T | PASS (measured) | Ring box: seal omitted because the loaded bag ejects the box; 'seal it inside the zip-lock bag' has no check. |
| 5 | egoi:977511c0dd0349febb5f6300e | unchanged | 3+0/0/0/2 |  | PASS (measured: tissue 0; tool checks true = qualifiers) | Sweep tissue: tissue in dustpan CORE; 'leave tools resting on the table' is a named end-state clause (CORE, holds at start as a qualifier). |
| 6 | open:019fe71c-3f9c-401f-9d1d-a | loosened only | 1+0/2/1/0 | N | WEAK (only CORE: 0.126 m at start vs <=0.105 m; 21 mm nudge passes) | Bezel beside board is the only measured change; carrier snaps restate the start state. |
| 7 | egoi:eb65af8acfa441f2a281ef207 | PROVISIONAL | 17+1/0/0/0 | T | PASS (measured) | Four rings/cases/bags: seals removed (loaded bags eject cases); 'seal each case inside its bag' unmeasured. |
| 8 | eval:6a56e9ab28b14b029c57a17dd | gains CORE | 5+1/2/0/0 |  | PASS (measured: tissues 0; dustpan/broom on table true = qualifiers) | Sweep 3 tissues; broom placed 'next to the dustpan' is named but unchecked. |
| 9 | egoi:8be6936c868c4f9294a44baab | PROVISIONAL | 25+2/0/0/0 | T U W | PASS (measured) | Clasps bagged: 'roll the bag closed' has no check (notes admit); next batch identities are arbitrary names; notes still say VALIDATION FAILED (clasp moved 9.4 m). |
| 10 | eval:5cf4ad716e294974927ab964b | loosened only | 2+0/2/0/0 |  | PASS (native source_initial: Inside false, gap 35.6 mm) | Gum container upright in bowl (native eval). |
| 11 | egoi:08dbb2f20681410fbbb36beb4 | loosened only | 3+0/7/0/1 | W | PASS (measured: rice-in-pan 0; others true = qualifiers/preservation) | Rice scoop: rice in pan CORE; mug back on table CORE; spot/spill/pot/pan are DETAIL. |
| 12 | reka:87721617-f096-41f3-8f18-6 | loosened only | 1+0/1/1/0 |  | PASS (notes: measured start 0.020 m, joint 0) | Feed to target: one CORE (bar at target); joint travel is the same meaning. |
| 13 | eval:c5a56d60b76b446bb2d54b583 | PROVISIONAL | 20+1/53/0/0 | S W | PASS for task spools (measured 0); 43 preservation checks true at start (DETAIL) | 12 spools to fill 3 compartments, but checks require 10 named spools assigned to fixed compartments (robot_instr cap 'at most 10'); 'until all compartments are full' cannot pass. |
| 14 | eval:a751cc7a83f6469eab0708bd9 | loosened only | 2+0/3/0/0 |  | PASS (measured: on-plate 0) | Bottle upright on plate (eval package). |
| 15 | egoi:GX011080_907a6c41d2ed | loosened only | 4+0/0/0/0 | W | PASS (measured) | Two stacks of two: named cartons in fixed slots (notes: permutable); slot fill 0.99 is pose replication. |
| 16 | egoi:9b0e9e45016c4820a312c21cd | loosened only | 7+0/2/1/0 | N | PASS (measured; sleep end-state true at start -> PROCESS) | Printer: toner swap, paper load, cover/drawer closed are CORE; wake-then-sleep is history only. |
| 17 | eval:b646bcb9783e46a495a89cfa5 | loosened only | 12+0/6/0/0 |  | PASS (measured) | Six parts upright in a row in the leftmost compartment. |
| 18 | eval:a9d3f25194694c9297c12598a | loosened only | 2+0/3/0/0 |  | PASS (native source_initial: OnTop false, gap 29.8 mm) | Bottle upright on plate (native eval). |
| 19 | egoi:d6ccbd7667bf4d5192e1a7d18 | unchanged | 4+0/0/0/4 |  | PASS (measured) | Sweep 2 tissues; tools on table CORE (qualifier); speed/hands-clear are the generic settle rule. |
| 20 | egoi:GX011083_ab9e8732125a | loosened only | 5+0/0/0/0 | W | PASS (measured) | Tins 2 right / 3 left: canonical tin names (notes: permutable). |
| 21 | egoi:GX011145_1fdd67b368b4 | gains CORE | 1+1/0/2/0 |  | PASS (measured 0.2085 vs 0.12) | Wristbands: grouping checked, 'on the white work mat' not; fold holds at start; wipe is history. |
| 22 | egoi:9b910aa3bfdd482faac19d534 | gains CORE | 1+1/0/1/0 |  | PASS (measured: pending/0) | Printer: paper in cassette CORE; 'close the cassette' unchecked; wake/sleep is history. |
| 23 | egoi:93f66181c93549319faa84a60 | gains CORE | 24+1/8/0/0 | N W | PASS (measured), but tag_05 leaf alignment starts 1.4 mm from passing | Hang-tag bundles: pairs aligned + in bundles CORE; 'strings at the top' unmeasured (notes: 180-deg flip undetected); pair identities arbitrary. |
| 24 | egoi:e1461cffa5a54a17b30c3ea12 | loosened only | 4+0/0/0/0 |  | PASS (measured) | Bind two stacks + place beside array: encircles CORE; fixed destination footprints loosened to 'beside the array'. |
| 25 | open:019ff582-3b33-41cf-a554-8 | gains CORE | 3+1/6/0/0 | W | PASS (static from manifest: cover 7.5 mm, snaps snapped) | Phone cover: 'to the right of the phone' unchecked (distance only); mechanism separates are second checks. |
| 26 | eval:93721b0e12f84290b436cc8a5 | loosened only | 1+0/3/0/1 |  | PASS (measured) | Adapter plugged: plug state (receptacle-specific, pose-verified) is CORE; height/slot distance duplicate it. |
| 27 | eval:d0f2729536564397b44cf4f5f | loosened only | 13+0/16/0/1 |  | PASS (measured) | Band round stack + onto pile: encircles + tags in pile region CORE; rest DETAIL. |
| 28 | egoi:GX011214_9122f3c3922c | gains CORE | 1+1/2/0/0 | W | PASS (measured) | Tape round wrist: pin snap CORE but a closed loop off the wrist also snaps; 'around the wrist' is proxied by housing distance/height. |
| 29 | open:019ff5e9-ff56-4360-96a5-6 | gains CORE | 3+1/0/0/0 | N W | WEAK (static: phone 0.085 m vs >=0.091 m, 6 mm; cover/bit start values unresolved) | Phone/cloth/screwdriver set: 'slide left' has no direction and starts 6 mm from passing; 'move the cloth aside' unchecked. |
| 30 | egoi:61bf74b6dc4243efbb294e09c | loosened only | 15+0/0/0/0 | W | PASS (measured) | 15 domes snapped: domes are identical, sockets fixed per dome. |
| 31 | egoi:Video_1a85c6ebe916 | gains CORE | 2+1/2/1/0 | N W | PASS (measured; sleep end-state true at start -> PROCESS) | Printer: drawer 'close it' unchecked; toner cover OPEN is gated though not in the instruction (a policy that closes it fails). |
| 32 | eval:6222d7f1d70a4625a53543505 | loosened only | 1+0/3/0/0 |  | PASS (measured) | Camera on plate. |
| 33 | egoi:6e218b94986e440b917048eaf | unchanged | 19+0/0/0/0 |  | PASS (measured) | 19 distinct keycaps snapped into their sockets (identities matter). |
| 34 | eval:GX011519_24339eb3df01 | PROVISIONAL | 8+0/3/0/2 | U | PASS (static: cards 0.41 m from pile) | Stamp cards: 'stamped' (one impression per card) sits only in level2_checks; ink is not modelled. |
| 35 | eval:7a27c4321cc5422f9dbbcb629 | loosened only | 1+0/3/0/0 |  | PASS (measured) | Camera inside bowl. |
| 36 | cary:EM1-1129 | gains CORE | 5+1/0/0/0 | W | PASS (measured; lay-flat height starts 3 mm from passing, conjunction holds it) | Unplug middle adapter + lay left: direction 'left' unchecked; keep-others-inserted is CORE (instruction is about not disturbing). |
| 37 | open:019fd55c-05f0-4447-9d8f-6 | gains CORE | 3+1/3/0/0 | W | PASS (static: screw joints loose) | Three screws seated CORE; 'retrieve the fourth screw from the bowl' unchecked; screws pinned to holes. |
| 38 | cary:EM1-0616 | loosened only | 2+0/2/0/0 |  | PASS (measured) | Bottle upright in plate centre. |
| 39 | egoi:GX011103_e02b3d733f7c | loosened only | 18+0/12/0/0 | W | PASS (measured) | Six fasteners inserted flush: snaps + flush distance CORE; fasteners pinned to holes (notes: any bijection). |
| 40 | eval:0620b475aaf7430fa3159cd20 | loosened only | 5+0/3/0/0 |  | PASS (measured) | Sweep 3 tissues + broom back on table. |
| 41 | open:019ff59e-953c-4dcc-83ee-7 | loosened only | 3+0/1/1/0 | N | UNKNOWN for distances (no poses for region targets); mechanism CORE false at start | Screws: 'tighten the existing screw' is seated at start (history only); new screw seated + screw/driver brought to bracket CORE. |
| 42 | egoi:Video_8f49bc4cd77a | loosened only | 13+0/0/0/0 | W | PASS (measured) | Disassembly: frame_a-in-left-region is from the final frame, not the instruction; frame separation uses origin distance (0.263 m at start). |
| 43 | open:019fe130-c77b-4567-8909-a | loosened only | 1+0/1/1/0 |  | PASS (measured) | Card into sleeve. |
| 44 | open:019ff06f-5c70-4715-b42f-2 | loosened only | 6+0/2/1/0 | N | WEAK (static: fasteners 0.087-0.115 m vs >0.12-0.13 m) | Optical pickup: unplugged/lifted/fasteners cleared CORE; fastener clearance starts 5-33 mm short of passing. |
| 45 | open:019ff587-6976-441c-84f0-a | PROVISIONAL | 0+1/0/3/0 | U W | PASS (static: device z 0.772, upright 1.0) | Wipe device: all checks grade a hand-held tilted pose; the outcome (surfaces wiped) has no end-state measure. |
| 46 | egoi:raw_df2bca5499d8 | PROVISIONAL | 6+1/0/0/0 | U W | PASS (measured) | Clip cards: 'fit clips along the slit' is proximity <= 55 mm (a clip lying beside the card passes); blank card named. |
| 47 | egoi:GX011421_d2b9940a8f35 | loosened only | 7+0/3/0/0 |  | PASS (measured) | Unbox: flap open + items out of bag/box on table CORE; layout regions and pairwise gaps are video-specific. |
| 48 | eval:1f6dace3620f43c8ad486ff72 | loosened only | 1+0/5/0/1 | W | PASS (static: charger unplugged) | Charger into 'an open socket': plug mated only to the third outlet (any open outlet should pass). |
| 49 | cary:EM1-0725 | loosened only | 3+0/1/0/0 |  | PASS (measured) | Lid unscrewed, flat, left of jar: 0.14 m separation is from the video. |
| 50 | cary:EM1-0378 | gains CORE | 1+1/1/0/0 |  | PASS (measured) | Camera face-up in bowl: face-up named but unchecked. |

## 2026-11-15T18:28Z tri6 session 1 start: triage of my 10 rows (notvalid58_v2 assign=tri6)
- Held by live agents, skipped (NOTE): 8b05e381 (tri1: triage claim + active stack-collapse twin fix since 17:47Z); 77a9ce61 (fixes_staged __fg1, kit-published 16:32Z, release pending fg1);
  8c34603b (__fg1 ACCEPTED 08:39Z); raw_88898040dccf (__fg1, 12:01Z); d69e0064 (__tri2 ACCEPTED + triage claim); de811901 (__tri3 ACCEPTED + triage claim).
- Mine and in work: 26552dad, e77b8baf, 1e6e342c: old ACCEPTED stagings (fixer1ag/fixer2, Nov 13-14) verified on old graders only. Re-verify jobs queued
  (jobpool 4_tri6_t6rv_26552 / t6rv_e77b / t6rv_1e6e: L1 x2 + measure_start, live graders, exact bundles: film out isaac b29b6004 / to_gcp packages).
- 019ff5d7_seg_2: claimed (scratch/triage/claims/<sid>.tri6; tri1's 13:29Z claim was classify-only). DECISION below.

## 2026-11-15T18:28Z DECISION: openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2 label check (distance(adhesive_label, red_device) <= 0.012)
Facts: task "Apply the printed label to the red device ...". The twin bonds the active label with its corner at housing-local (-7.1,-5.9,+6.8) mm, running 46.8 mm
toward the key ring, so its centroid is ~16 mm along + ~5 mm across + 6.8 mm normal = 19.2 mm (start, and every L1 run). The label is exported as cloth attached to
/Device/housing, so no goal (L1) and no robot (L2) can move its bonded footprint: the check is unreachable as built. The twin's own stock devices (scene.py
stock_label_*, xform at device centre + 6.6 mm normal) carry their labels CENTRED, and the contact sheet (ref/contact.jpg 3-9 s) shows the label mid-body.
Options:
 (1) Move the check unchanged to Level 2 (tri3 draft scratch/tri3/019ff5d7_seg_2_label_l2/, event precedent). Not recommended: the bonded label can't reach 12 mm at L2 either.
 (2) RECOMMENDED: twin geometry fix. Bond the active label centred on the housing like the stock labels (corner -> local (-23.4,-10.8,+6.8) mm). The start keeps
     the clip's "touching at one end, projecting end free", so start stays > 12 mm. The check and threshold stay unchanged. Needs a kit re-export, with a check
     that holds_at_start stays false (I will measure it).
 (3) Threshold 0.012 -> 0.020: rejected, it already holds at start (19.2 mm) and can't tell applied from not applied.
The other 5 checks (device + cord in the sleeve, sleeve in tray, seal closed) need a packed goal either way. I'm working on that now on the live film bundle.

## 2026-11-15T18:40Z DECISION: eval_4__1e6e342c37f84ad78dd43d06a4c76fa0: L1 is vacuous (every L1 check holds at start)
Task: "Pick up the action camera from the glass table and adjust the position of the white ceramic bowl on the tabletop."
Re-verify job t6rv_1e6e (live level1 91b54a6f / doab_eval f4912395, to_gcp package scene.usda sha256 13c920b9): L1 PASS 5/5 stable x2. But measure_start
also passes 5/5 (checks_pass true at start), so the L1 pass shows nothing. The 5 L1 checks are bowl on table (containment, height), bowl upright,
camera not in bowl, camera not on floor. All are true as built. The only state change in the task (camera held clear of the table) is at Level 2
(fixer2i, held-clause precedent). "Adjust the position of the bowl" has no measured target.
Options:
 (1) RECOMMENDED: record 1e6e as L1 NOT APPLICABLE (no L1-reachable state change; the task is certified at Level 2 by the held clause). Release fixer2's package as is.
     L1 stays trivially PASS. No check is relaxed or dropped.
 (2) Add an L1 check for the bowl adjustment, e.g. bowl displaced >= X m from its start pose on the table. That's a new check with an unsourced X (task change);
     only if the native source gives a target pose.
 (3) Leave it not valid.
Nothing staged for 1e6e until you answer. Evidence: gs://rss-frozen1000-sync/jobpool/out/tri6/t6rv_1e6e/out.tgz (level1_1/2, start/measure_start.json).

## 2026-11-15T18:56Z 019ff5d7_seg_2 packed-goal test: gate failed, cord springs back; stopping here pending the label DECISION
- Goal tried (work/d5d7/mkgoal_t6.py, job t6pk_d5d7a, isaac_pack d60145c7 on the live film bundle 05:19Z, no export): device flat, label up, centred in the sleeve.
  spring_cord still threaded through the eyelet (seg_000 15 deg off the ring plane; the eyelet is a real 16-cube ring, inner r ~4.5 mm) and laid as a flat
  10 mm hairpin beside the device. Block 103 x 50 x 16 mm, inside the interior uv (115 x 74), tent 20.6 mm, edge stretch max 2.01 (fg1 b15r stack: 2.03).
- Pack drape OK (film settled 1.25 s, no film point inside any item). The release settle diverged: item speed rose 0.2 -> 1.85 m/s over 1 s, housing tilted 157 deg,
  drift 0.24 m. Gate: containment device 0.0, cord 0.0. Joints between the seal's closed strips were reported "disjointed body transforms" (snap) at release.
- Likely cause: the cord's rod joints. They are angular drives with target 0 at the export pose (stiffness 1.5e-5..4.9e-5 per joint, damping ~1e-7), on 0.2 g
  segments. Any layout away from the hanging 109 mm double-helix rest stores bending energy, and the release whips it out. With the rigid as-built cord shape it
  doesn't fit (fg1 b15p/q/r: side by side needs a 160 mm film perimeter vs 148 mm; stacked, the film stretches 2.03x).
- So a packed goal for this sleeve probably needs the cord's rest shape or damping looked at: a coiled lanyard is very compliant in reality. That's a twin
  material question; no measured source in the twin, REPORT says the cable response is uncalibrated. Not changed by me.
  Suggest the coordinator handles it together with the label DECISION (both need a twin re-export through the kit). Scene left claimed by tri6, no staging.

## 2026-11-15T19:02Z REQUEST RELEASE: eval_1__e77b8baf86e146188f6bf05daa75271f (goal-not-shown re-run, no package change)
- Staging: gs://rss-frozen1000-sync/fixes_staged/eval_1__e77b8baf86e146188f6bf05daa75271f__tri6/ (ACCEPTED, VERIFY.json, FIX.md, goal_used.json, empty DIFF.patch, results/).
- Package = to_gcp/doability/<sid> (scene.usda md5 fa278319003fbe9c3eb23b9ae9662c6d, sha256 1a268461...; task_rss.json 4336a399; doab_info f01d6954) = fixer2p's
  ACCEPTED staging (fixes_staged/eval_1__e77b8baf86e146188f6bf05daa75271f, 2026-11-14). If NAS still has the pre-fix package, apply that staging's DIFF.patch first.
- Goal unchanged: goal_used.json 0d9ce70555786b09d985ed0bf2ecffc7 (no .npy). L1 on the live graders (level1 91b54a6f, doab_eval f4912395) in pool job t6rv_e77b:
  21/21 pass, stable, twice. Start: 2/21 checks hold, checks_pass false, stable.

## 2026-11-15T19:02Z NOTE 26552dad: staged fixer1ag goal fails the live level1
- t6rv_26552 (film out isaac b29b6004, src twin task d7808df4): 26/26 checks pass, stable, x2. But deformable_goal_ok is false: 1 film point of plastic_bag_1 sits inside
  rubber_band_012, in both runs (the same point fixer1ag's f3 run reported; the old level1 471fbd16 didn't gate on it). Start 0/26.
- Re-pack running (same isaac_pack method, live bundle): t6pk_26552a (f5 cfg + release_settle), t6pk_26552b (clear 3.5 mm, drape 10 s).

## 2026-11-15T19:03Z inbox 18:31Z/18:44Z/19:00Z/19:01Z handled
- 1e6e342c: L2_ONLY noted, nothing staged by me.
- Re-score list: 26552dad and e77b8baf are on it. My e77b8baf REQUEST RELEASE above is redundant if the re-score already covers it (it matches: 21/21).
  26552dad: I withdrew my re-pack jobs (t6pk_26552a/b) as asked. Heads-up for the re-score: on the live level1 the released goal gives 26/26 checks but
  deformable_goal_ok false (1 film point inside rubber_band_012, 2/2 runs, job t6rv_26552). If the re-score says the same, I'll re-pack it (inputs ready in jobs/).
- 019ff5d7: option (2) taken, starting the label twin fix + cord diagnosis now.

## 2026-11-15T19:07Z REQUEST: relay to f7c / film (rod export): coiled spring cord exported with the straight wire's bending stiffness (019ff5d7 seg_2 spring_cord)
Evidence (live film bundle film_reexport/out/<sid>/isaac, 05:19Z; job t6pk_d5d7a):
- Twin: rss.rod spring_cord, wire radius 0.8 mm, E 8e7 Pa, 293 nodes on two 17-turn helices (coil D 6.6 mm, pitch 4.3 mm), natural length 0.82 m of wire.
- Isaac export: 24 rigid segments along the COIL AXIS (centre spacing 8.1 mm, total 195 mm), D6 joints with rotX/Y/Z force drives at target 0 at the export pose,
  stiffness 7e-6..4.9e-5, damping 2e-8..1e-7 (960 Hz TGS). stiffness x segment length (USD drive stiffness is per degree) = 2.4e-5 N m2,
  which equals EI of the straight wire (8e7 x pi r^4/4 = 2.57e-5). A close-coiled spring of that wire bends ~10-20x softer
  (E d^4 p / (32 pi D (1+E/2G)) ~ 1.5e-6 N m2).
- Effect: any goal that lays the cord out of its hanging double-helix export pose stores ~0.02 J in the joints. On 5 g of cord that's ~2.8 m/s, and the
  release in t6pk_d5d7a reached 1.85 m/s and threw the device 0.24 m. Laid as-is (rigid), the cord doesn't fit the sleeve (fg1 b15p/q/r).
  So the packed goal for this scene is blocked by the cord's exported stiffness, not by layout.
Ask: is the rod export meant to keep the coil compliance (rotational stiffness from the helix's effective EI, or a rest shape that isn't stiff about the
export pose)? If it's an exporter fix, 019ff5d7 is the test case. Material values have no measured source (REPORT: cable response not calibrated).
Alternative if you prefer a twin-side change: a softer working E for the cord recorded as a plausible working value. Please DECIDE; I won't change the cord myself.

## 2026-11-15T19:19Z DECISION needed again: 019ff5d7 seg_2 label. Option (2) as approved can't keep holds_at_start false
Test t6ms_d5d7L1 (export with fg1pkg f350957d pipe + isaac_check + measure_start; twin = film src + scene.py patch work/d5d7/label_centre.patch,
inputs gs jobpool/inputs/tri6/twins/d5d7_label1/scene.py). The label footprint is centred on the housing face. The start has the label tilted 60 deg about its far
long edge, and that edge is the only bonded row (dry .019 -> 11 bonds, as intended).
Result: the export lays the whole label flat on the face (all 66 points at housing-local z 6.7 mm; only the rest shape keeps the tilt). measure_start:
distance(adhesive_label, red_device) = 0.00678 -> HOLDS at start. The other 5 checks are false; stable. Without the omitted hand, nothing holds a free flap up, so any
centred, bonded label starts applied.
Options:
 (a) Centred flat label (my patch, or the simpler one: the old corner moved to centre, no tilt), with the check unchanged but holds_at_start true for that check.
     The scene's L1 stays meaningful (5 other checks false at start). Simplest, honest; the label clause becomes already done at start.
 (c) RECOMMENDED if (a) is unacceptable: keep the lifted start and support the flap's free edge on a small static prop, on this twin's own precedent
     ("the initial device is supported by arranged stock instead of the omitted human palm"). E.g. a stock_device-sized static block beside the device end.
     The start stays > 12 mm (designed 17 mm), and the goal presses the unbonded flap flat (centroid 6.8 mm). Costs one more export test.
 (b) Leave the twin as is: the check is unreachable. Not recommended.
Either way, the scene's packed goal is also blocked by the cord stiffness REQUEST above (f7c/film). Nothing staged for 019ff5d7 yet; claim kept.

## 2026-11-15T19:20Z WAITING: tri6 (inbox 19:14Z/19:17Z handled)
Done: e77b8baf (re-verify 21/21 x2; staged __tri6; coordinator: validity via the re-score, nothing more). 1e6e342c (L2_ONLY, coordinator).
Held by others, noted: 8b05e381 (tri1), 77a9ce61 / 8c34603b / raw_88898040dccf (fg1), d69e0064 (tri2), de811901 (tri3).
Waiting on:
- 26552dad: the fixed re-score. I expect deformable_goal_ok false (1 film point in rubber_band_012, job t6rv_26552). A re-pack (t6pk_26552a, claimed before my withdraw) is still
  running in the pool; if the re-score fails I'll use its result (or re-pack) and stage.
- 019ff5d7: your pick of label option (a) or (c) (DECISION above), and the film agent's cord-stiffness exporter fix (your 19:14Z). Claim kept; nothing staged.
No local processes. Session ends.

## 2026-11-15T19:48Z 019ff5d7 label (c): prop twin under test; inbox 19:26Z handled
- Twin fix work/d5d7/twinfix/scene.py (patch work/d5d7/label_prop.patch vs original): label centred, start flap lifted 60 deg about its bonded far edge, free half resting on a static 'label_prop' (4x4x38 mm stick, world-welded, touches only the flap underside; 9 mm clear of the face, >36 mm from the eyelet/cord). Dimensions = working estimate, recorded in the twin note.
- Why a prop is needed: t6ms_d5d7L1 showed the flap is lifted in the exported rest shape but the twin settle drops it flat under gravity (points flat, restShapePoints lifted).
- Start-state test t6ms_d5d7L2 queued (pool, prio 4). Pass = stable, label distance > 0.012 (design 16 mm), holds_at_start false.
- Other rows: 26552dad/e77b8baf/77a9/8c34/8889/d69e/de81 all on rescore_queued -> waiting for the re-score. 26552dad re-pack t6pk_26552a failed the gate (film pts in 3 bands) - not pursued while the re-score is pending. 8b05e381 still held (tri1 claim; f7e band jobs).

## 2026-11-15T20:30Z 019ff5d7 label (c): start verified; twin staged (not yet ACCEPTED)
- 4 mm stick prop (t6ms_d5d7L2) failed: the label is too limp to rest on a stick and sagged onto the face (local RSS settle diag, GPU, not Isaac). Replaced with a 3 mm static plate under the whole flap (45 x 18.6 mm, 0.8 mm gap, world-welded, >1.5 mm clear of the housing; working-estimate dimensions, noted in the twin).
- t6ms_d5d7L3 (kit-identical export, settle 100, Isaac start, live level1 91b54a6f / doab_eval f4912395): stable=True, label distance 0.0175 m > 0.012 -> holds_at_start false. Check and threshold unchanged.
- Staged twin: gs://rss-frozen1000-sync/fixes_staged/openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2__tri6/ (staged_twin/scene.py md5 ff4abf1d5b955efd71efc560de73d592, DIFF.patch, STATUS.md, results/). No ACCEPTED yet.
- Blocked: the packed goal waits on the film agent's cord-stiffness exporter fix (not in kit yet: publish_fix.sh is still 58feefcb, 17:49Z). Once it's live I'll pack the goal (work/d5d7/mkgoal_t6.py), publish through kit v7 and run L1.

## 2026-11-15T20:30Z WAITING: tri6
- 019ff5d7: waiting on the cord exporter fix (film). REQUEST: relay to film - tell tri6 (inbox) when the helix bending-stiffness export is in kit v7.
- 26552dad, e77b8baf, 77a9ce61, 8c34603b, raw_88898040dccf, d69e0064, de811901: waiting on the re-score (no results posted yet in scratch/tri3). 8b05e381 is held by tri1. 1e6e is done (L2_ONLY).

## 2026-11-15T20:55Z NOTE: tri6 work-stealing (inbox 20:44Z)
- Checked every non-tri6 row with no fixes_staged/<sid>__tri*, no live claim, not on rescore_queued.tsv. Results:
  - TAKEN (claims written in scratch/triage/claims): egoinfinity__Video_8e0ce819f1da (tri2, scene_defect), raw_7543ceeac700 (tri3, other), egoinfinity__84d6a129f48e4aea8a256564a738e8db (tri5, scene_defect).
  - SKIPPED, held: 535f7809 (tri1 claim), 0ebed0ea + 898c69ae (tri4 pool jobs pk*/l1_898cp), GX011574 (open_list: live:f7e), egoinfinity__raw_81aae0002258 (film livefull/selfcoll jobs today, 14:46Z; charms pass through the pouch film = film's area), 39fc7ea2 + 6dd5c6df (fg1 stagings).
- Video_8e0c: job t6rv_v8e0 queued (live L1 x2 on the film LIVE bundle out/ scene.usda 2ad97de3 + the from_gcp 82deg goal 24582210). The film job's L1 (old grader 6cb7a08e) read the screws 'loose' with both seated joints still ENABLED, no joint breaks, left screw 0.2 mm / 0.4 deg tilt (only the spin about its axis was off, 7.6 deg), right 1.8 mm / 7.8 deg tilt. The live grader treats spin as free, so this may already pass.

## 2026-11-15T20:55Z DECISION: raw_7543ceeac700 -> Level 2 (fold precedent)
- The 4 failing checks are the carton flap tips in the flap-open regions (task: "fold all four cardboard flaps outward"). The 6 rigid checks already pass and are stable in L1 (fixer1c staging egoinfinity__raw_7543ceeac700, usd_export 791772fd).
- A Level 1 goal can only place the carton as a body. An opened-carton goal would need the flaps folded about creases that have plastic yield (rss:crease plasticRate 1, yieldAngle 0.25). That is a sheet fold, so the "film folds -> L2" precedent applies.
- Recommend: Level 2 with the checks unchanged (no L2 result for this sid in auto_l2op or level2gap yet, so it needs queueing). Alternative: a simulated opened-carton particle goal, which is a new goal-generation mechanism (a1 family), so I'm not doing that without approval. I've moved on.

## 2026-11-15T20:55Z REQUEST: 84d6a129 snapped TPU case launches the shell (exporter: no collision filter on the snap attachment). Relay to film/f7c.
- Scene egoinfinity__84d6a129f48e4aea8a256564a738e8db, film LIVE bundle out/isaac/scene.usda md5 13bf7903 (ACCEPTED 10:36Z, pipe faeb6dd5). Its own l1_patched: case_snap snapped + foam pass, but inner_shell_1 moves 158 m after settle (stable=false), so outer_case_1 containment = 0. The from_gcp L1 agent saw the same in 3 runs (56 m, 0.125 m, 61.8 m) with the case at the exact snap positions; the stacks under it moved <= 2.6 mm.
- Evidence: /root/Mechanisms/case_snap/patch is an OmniPhysicsVtxXformAttachment gluing 779 of 1166 outer_case_1 nodes to inner_shell_1. The stage has NO collision filter (0 CollisionFilter / ElementCollisionFilter prims), so the attached TPU nodes still collide with the shell they are glued into, and some anchors lie inside the shell's colliders. The attachment fights the contact solver, and the pair launches.
- Ask: the exporter writes an element collision filter for the attached nodes of the soft attachment (outer_case_1 <-> inner_shell_1) for each snap patch, or the snap-state prims filter the pair. I'm not changing the twin. I'll L1 the existing goal (from_gcp doability_level1 make_case.py) once a filtered export is live.

## 2026-11-15T21:23Z NOTE: Video_8e0c twin parameter fix -> kit v7 pool publish posted
- t6rv_v8e0 (live graders 91b54a6f/f4912395, film LIVE bundle 2ad97de3, from_gcp 82deg goal 24582210): 6/8, stable, in 2 identical runs. Both seated_1 screw locks BREAK in the settle (joint_breaks), while the screws stay in their seats (0.8 mm, tilt <= 3.6 deg), so they read 'loose'. This confirms the from_gcp L1 diagnosis.
- Fix (material/mechanism parameter, no new mechanism, checks and goal unchanged): crack_torque 0.5 -> 4.0 N m on both pivot screws. The twin's own note called 0.5 N m "a typical Allen-key tightening torque for an M6-M8 furniture bolt", but that torque is a few N m (a class 8.8 M6 is rated about 10 N m). 4.0 is a plausible working value with no measured source, recorded as such in staged_twin/REPORT.md + FIX.md.
- Staged fixes_staged/egoinfinity__Video_8e0ce819f1da__tri6 (staged_twin, goal_used.json, FIX.md, pre-kit ACCEPTED). KIT_CHECK_ONLY ok (patch modifies REPORT.md + scene.py only). KIT_POOL=1 publish posted: jobpool/out/film/kitpool_nity__Video_8e0ce819f1da_20261115T212157Z. If L1 passes, REQUEST RELEASE follows.
- Not changed: the l2op L2 jobs queued for this sid (7_l2op_*) run on the old bundle.

## 2026-11-15T22:10Z DECISION: Video_8e0c - seated pivot screws don't clamp frame_outer (the mechanism lacks a preload)
- Kit v7 pool publish (crack_torque 4.0) FAILED, so nothing was published (verify_kit/egoinfinity__Video_8e0ce819f1da/run_20261115T212157Z). L1 on the new bundle: both screws now read 'seated' (locks hold, 0 mm / 0 deg), but frame_outer collapses (height 0.068 m) and ends 0.61 m from screw_right; support_ring follows; unstable. 5/8 vs 6/8 on the base.
- Reading: both rss.screw joints lock the screw to frame_inner only. frame_outer sits on the screws through clearance bores and nothing clamps it, so a seated screw carries no head preload. With 0.5 N m the locks broke and the screws spun with frame_outer, and that friction happened to hold the frame open. With 4.0 N m the screws hold, and frame_outer pivots freely and falls. Neither run is the real mechanism: a real tightened pivot holds the open X by clamp friction between frame_outer and frame_inner.
- Options:
  (a) model the clamp: the seated state also enables a breakable frictional pivot lock between frame_outer and frame_inner. Its break torque = clamp friction torque from the preload (working value, recorded). This is a new mechanism element, so it needs approval. Recommended.
  (b) Level 2 per the precedents (L2 jobs are already queued by l2op for this sid). The L2 robot also faces the same missing clamp.
  (c) keep 0.5 N m and accept 'loose'. Declined by me: the check would never pass.
- The staging fixes_staged/egoinfinity__Video_8e0ce819f1da__tri6 is kept with ACCEPTED withdrawn and STATUS.md saying do not release. Moving on.

## 2026-11-15T22:35Z NOTE: inbox 20:57Z + 21:27Z handled
- 84d6a129: dropped (tri5 + f7c own it). My claim is removed. My 20:55Z REQUEST stays as evidence for them; no action from me.
- 019ff5d7 coil gate test: two pack jobs queued, both with the same inputs as t6pk_d5d7a (packed goal, cfg, twin, carried isaac_pack d60145c7). t6pk_d5d7S runs the shipped 9f710fff (same-day control) and t6pk_d5d7G the film graft fe075c9a. For each I'll report cord/item release speed (max item speed trace) and device throw (housing drift/tilt), then NOTE you.

## 2026-11-15T22:35Z REQUEST: film src upload for raw_7543ceeac700 (kit publish of the L2 task change). Relay to film.
- Staged fixes_staged/egoinfinity__raw_7543ceeac700__tri6 (staged_twin, FIX.md, goal_used.json, STATUS.md; no ACCEPTED yet). task.json 2c9befea -> a84bef8c: the 4 flap-tip checks moved UNCHANGED to level2_checks_tri6; the 6 rigid checks and scene.py 2764cf7a are unchanged.
- The kit refuses this until film_reexport/src/egoinfinity__raw_7543ceeac700/ (UPLOADED) exists. NAS: /mnt/nas/Finished_Scenes/eval_4/raw_7543ceeac700. Please upload it, and confirm the released twin = to_gcp/doability/egoinfinity__raw_7543ceeac700/twin (scene.py 2764cf7a, task.json 2c9befea). Then I publish via kit v7 (re-export, which also writes the particle_sets L2 needs), L1 on the new bundle, and REQUEST RELEASE.

## 2026-11-15T22:3xZ NOTE: coil-stiffness gate for 019ff5d7 seg_2 - the graft is WORSE than the shipped bundle at release. REQUEST: relay to film
- Same packed-goal release test (isaac_pack, same cfg.json, same goal_in, live level1 91b54a6f / doab_eval f4912395). S = shipped scene.usda 9f710fff (rss-pool-s11); G = graft fe075c9a (rss-fix-l4k). Results: gs jobpool/out/tri6/t6pk_d5d7{S,G}/out.tgz (pack/pack_result.json release_settle).
- Release peak item_max_speed: S 2.13 m/s at t=1.0 s (sampled every 0.25 s: 1.70/1.96/1.04/2.13/0.85, then <0.3; settles at 3.75 s; the earlier run gave 1.85). G 4.40 m/s at t=0.75 s (2.17/3.56/4.40/1.59/0.004; settles at 1.25 s).
- Device throw (housing): S drift 0.22 m, tilt 75.5 deg. G drift 2.54 m, tilt 166.9 deg (thrown out and flipped over).
- Cord drift max: S 1.08 m, G 0.55 m. Side effects in G: adhesive_label max_disp 2.26 m (S 0.46), seal bars moved 0.45 m (S 0.17), other-film p95 speed 4.48 m/s.
- The pre-release pack also differs: G's carried device+cord stands 20.9 mm high vs 16.0 mm, ends up outside the bag interior (inside_bag_interior false), with seam clearance 1 mm (S 5.7 mm) and tent edge stretch max 2.46 (S 2.01). The stiffer coil doesn't lie in the device's sleeve rest pose, so it loads the tent before release and then kicks the device out.
- Both gates FAIL (red_device and spring_cord value 0 / 0.17). The graft does NOT pass as gate evidence: the cord no longer springs as far itself, but the stored energy now throws the device. Next check I suggest: does the goal cord pose (hairpin threaded through the sleeve, work/d5d7/mkgoal_t6.py) fit within the helix's real bend range? If not, the goal pose isn't reachable for a real coil and needs a looser routing (my side). Waiting for film/coordinator on which way to go.

## 2026-11-15T22:25Z NOTE: inbox 22:14Z handled (after-release list); WAITING
- Video_8e0ce819: stopped. Staging fixes_staged/egoinfinity__Video_8e0ce819f1da__tri6 keeps ACCEPTED withdrawn, and STATUS.md now reads 'DO NOT RELEASE, after-release list'. What I found: the seated pivot screws lock only to frame_inner. frame_outer is unclamped, with no preload, and collapses (kit v7 pool publish L1 5/8). Option (a), a modelled clamp friction lock, is for later. I staged nothing else from the after-release list.
- Work-stealing re-scan: no free rows left. GX011574 (f7e), c1bce19b (human review), 84d6 (tri5/f7c) and b0d62d1d (film) are all held or kept.
- Open, waiting on others: raw_7543 needs the film src upload (film_reexport/src/egoinfinity__raw_7543ceeac700/ still missing). 019ff5d7 seg_2 needs the film/coordinator direction on the coil (graft gate failed, NOTE 22:3xZ). Nothing is running locally. Ending the session.

## 2026-11-15T22:40Z NOTE: raw_7543 kit publish queued
- The film src for egoinfinity__raw_7543ceeac700 is uploaded. Its twin equals my base (scene.py 2764cf7a, task.json 2c9befea); the only change is task.json a84bef8c (4 flap checks moved to L2).
- Kit v7 (publish_fix 58feefcb, graders level1 91b54a6f / doab_eval f4912395 checked on this VM): KIT_CHECK_ONLY passed. The KIT_POOL job kitpool_finity__raw_7543ceeac700_20261115T223951Z is queued. DIFF.patch changes task.json only and deletes no files.
- REQUEST RELEASE follows if the kit passes L1 (6 rigid checks).

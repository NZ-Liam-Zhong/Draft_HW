## 2026-11-14T09:14Z tri2 triage of 58 (milestone)
Buckets: S staged-ACCEPTED 25 | A live owner 13 (f7c 8, f7d 2, f7e 2, human_review 1) | B check_defect 8 | C scene/goal 9 | D not_shown 3.
- Key finding: 25 of my 58 (plus human_review 019fd6c0) already have an ACCEPTED staged fix in gs://rss-frozen1000-sync/fixes_staged/<sid>/
  (all ACCEPTED 11-13/11-14, after the L1 runs the triage csv cites). The triage csv says "no release since freeze", so these are NOT_VALID only
  because the staged fixes were never released / re-scored. They need release + L1 re-score, not new fixes. List: agents/tri2/work/triage_table.md (S rows).
- Video_8e0ce819: deferred:after-release by user (11-13), classified, not touched.
- Toolkit here is current (doab_eval 9aaf819a, level1 a7e271c4). Re-running the last L1 goals of the 19 B/C/D scenes under it now (4 Isaac slots).
- Started fixes (task.json check edits, recorded in check_edits_tri2): GX011477 + 019fea70_t0156 held clause -> Level 2 (precedent);
  GX011103 redundant frame=body_local key; caryx EM1-0310 undefined landmarks bottom/top_center -> their noted definitions; GX015699 radius_b to the glass bore.

Triage table:
| bucket | scene | failure_class | owner_now |
|---|---|---|---|
| A:f7c-film | GX011507_26a25e1d2475 | scene_defect | film |
| A:f7c-film | b9f270766e6b4618bb9c15c7273aa4b2 | not_shown | unassigned |
| A:f7c-film | egoinfinity__00be8c5b61e74e00a2a598187f1d63e3 | not_shown | unassigned |
| A:f7c-film | egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8 | goal_invalid | fixer1c |
| A:f7c-film | egoinfinity__45867f5cecf14286a1bf9a792aa0dfd8 | not_shown | unassigned |
| A:f7c-film | egoinfinity__6899141aafdd41e298a1194e814aa69e | not_shown | unassigned |
| A:f7c-film | egoinfinity__77a9ce61eed145f58b82feb627697e8c | not_shown | fixer1c |
| A:f7c-film | egoinfinity__cb12f671cc7a4be5b1c1e3b33fde2d6d | not_shown | unassigned |
| A:f7d-volbind | egoinfinity__GX011127_cac55dfd2113 | check_defect | evaluator |
| A:f7d-volbind | egoinfinity__GX011128_c1649ebaf7a7 | not_shown | unassigned |
| A:f7e | 898c69aef4b543dd83b519b8462f6d53 | not_shown | unassigned |
| A:f7e | GX011574_5ebbae78be99 | other | fixer1c |
| A:human_review (+ACCEPTED staged fix) | openaoe__raw_019fd6c0-66ed-4c1c-814d-d8cfac6b172c_seg_1__t0249 | goal_invalid | human_review |
| B:check_defect | GX011477_0608310d2dd9 | check_defect | evaluator |
| B:check_defect | caryx__EM1-0310 | check_defect | evaluator |
| B:check_defect | egoinfinity__GX011103_e02b3d733f7c | check_defect | evaluator |
| B:check_defect | egoinfinity__GX015699_8211947d119a | check_defect | evaluator |
| B:check_defect | egoinfinity__ea83fcee31924b9f9243ecc0caecd256 | check_defect | unassigned |
| B:check_defect | holoassist__R150-02Sep-Graphicscard | check_defect | evaluator |
| B:check_defect | openaoe__raw_019fd5ca-ad84-4aca-9e7f-9a88ceb0d69c_seg_2 | check_defect | unassigned |
| B:check_defect | openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156 | check_defect | fixer1c |
| C:goal_invalid | egoinfinity__Video_74b66f021ad0 | goal_invalid | unassigned |
| C:scene_defect | egoinfinity__04e8f42b17a84c1db7a5d2df6c342c88 | scene_defect | unassigned |
| C:scene_defect | egoinfinity__8b05e381eb0b419486478931465e9359 | scene_defect | fixer1c |
| C:scene_defect | egoinfinity__GX011137_55b8d7edeba0 | scene_defect | unassigned |
| C:scene_defect | egoinfinity__GX011212_d29fc8bb7779 | scene_defect | unassigned |
| C:scene_defect | egoinfinity__Video_8e0ce819f1da | scene_defect | unassigned |
| C:scene_defect | egoinfinity__raw_b1c4600e17c0 | scene_defect | unassigned |
| C:scene_defect | openaoe__raw_019fda41-f89e-4750-ba87-3a523551ade6_seg_1__t0135 | scene_defect | unassigned |
| C:scene_defect | openaoe__raw_019ff662-516f-4a6e-be6d-ddc354a4af3f_seg_2 | scene_defect | unassigned |
| D:not_shown | egoinfinity__Video_ba0295fc0962 | not_shown | unassigned |
| D:not_shown | egoinfinity__d69e00640c1d4d86b4efa53fa4e626a3 | not_shown | unassigned |
| D:not_shown | egoinfinity__raw_81aae0002258 | not_shown | unassigned |
| S:staged-ACCEPTED | 0a8734b471044db199b502995367ee52 | check_defect | unassigned |
| S:staged-ACCEPTED | 112768bda8b341c286ca377317c917bd | scene_defect | unassigned |
| S:staged-ACCEPTED | 1e6e342c37f84ad78dd43d06a4c76fa0 | not_applicable | fixer2f |
| S:staged-ACCEPTED | 20747e7463e2441aa249ae5845497259 | check_defect | unassigned |
| S:staged-ACCEPTED | 4638b554a98d447786f9e44b00ccb09b | not_shown | unassigned |
| S:staged-ACCEPTED | 568fcaea7541465e97eda800fa8e8967 | not_shown | unassigned |
| S:staged-ACCEPTED | 7ef6ee907b5d436ca9f98a8e27ea339d | check_defect | fixer2f |
| S:staged-ACCEPTED | 842483a2751448829f6538342f8ae238 | not_shown | unassigned |
| S:staged-ACCEPTED | GX011579_402110b7df75 | check_defect | unassigned |
| S:staged-ACCEPTED | a176627b349448d986a061aa612e60ba | not_applicable | fixer2f |
| S:staged-ACCEPTED | c5a56d60b76b446bb2d54b5832b5f32d | check_defect | unassigned |
| S:staged-ACCEPTED | e77b8baf86e146188f6bf05daa75271f | check_defect | unassigned |
| S:staged-ACCEPTED | egoinfinity__26d5f0149cbb4564b69b189133dd4c96 | not_shown | unassigned |
| S:staged-ACCEPTED | egoinfinity__449cf5695ec648e19bddc96c6adde6a2 | goal_invalid | fixer1c |
| S:staged-ACCEPTED | egoinfinity__7ea35b0d99a940c7837851d9715e0339 | goal_invalid | fixer1c |
| S:staged-ACCEPTED | egoinfinity__9e408b4b790e449d9c2e715863d33a95 | check_defect | unassigned |
| S:staged-ACCEPTED | egoinfinity__GX011063_16f57b0b922d | scene_defect | unassigned |
| S:staged-ACCEPTED | egoinfinity__GX011138_6080de17c2ab | not_shown | unassigned |
| S:staged-ACCEPTED | egoinfinity__GX011422_31cbe13196e7 | not_shown | unassigned |
| S:staged-ACCEPTED | egoinfinity__de811901812446d685fbd988bdc8b2f3 | goal_invalid | fixer1c |
| S:staged-ACCEPTED | openaoe__raw_019fdbd0-1052-4d41-b956-89b9d005d93a_seg_1__t0000 | not_shown | unassigned |
| S:staged-ACCEPTED | openaoe__raw_019ff07c-07ae-4300-b79f-0f9f7b5c4207_seg_1__t0248 | scene_defect | unassigned |
| S:staged-ACCEPTED | openaoe__raw_019ffb05-efde-4423-83b2-4f0d5cf39cb2_seg_1__t0000 | check_defect | evaluator |
| S:staged-ACCEPTED | openaoe__raw_139350_seg_19__t0094 | scene_defect | unassigned |
| S:staged-ACCEPTED | raw_830e9248a4ce | check_defect | unassigned |


## 2026-11-14T09:41Z REQUEST RELEASE: GX011103, GX015699, caryx EM1-0310, 019fea70_t0156 (task.json check edits only)
All: gs://rss-frozen1000-sync/scratch/tri2/<sid>/{FIX.md, DIFF.patch, staged_twin/task.json, check_ops.json, goal_used.json, results/<run>/level1|start}.
Only task.json changes (scene.py and bundles unchanged); every edit recorded in task.json check_edits_tri2 (old+new+why). Toolkit: doab_eval 9aaf819a, level1 a7e271c4.
- egoinfinity__GX011103_e02b3d733f7c: redundant "frame":"body_local" removed from 12 distance checks (was UNMEASURABLE; points are body-frame by definition).
  L1 PASS 30/30 stable on shipped bundle (fix1) AND on the accepted film re-export (fix1_fr); start stable, 30/30 agree with holds_at_start (both).
- egoinfinity__GX015699_8211947d119a: minor region tweak radius_b 0.032 -> 0.035 (glass bore 0.0341 + 0.9 mm; rigid brush tip always rests at r 0.03409).
  L1 PASS 2/2 stable, shipped + film re-export; start agrees (both).
- caryx__EM1-0310: undefined landmarks "bottom"/"top_center" written as their task-note definitions (lowest_point / body point [0,0,0.08084]).
  L1 PASS 3/3 stable (shipped; no film re-export for this scene); start agrees.
- openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156: held clause height(membrane, base)>=0.025 moved unchanged to level2_checks_tri2 (held precedent).
  L1 PASS 1/1 stable (shipped); start agrees. Independent of fixer1b's staged (not accepted) table-friction re-export.

## 2026-11-14T09:41Z Resolved by ACCEPTED film re-export (no fix of mine): ea83fcee, Video_ba0295
Re-checked under the current toolkit on gs://.../film_reexport/out/<sid>/isaac with the L1 agent's goal:
- egoinfinity__ea83fcee31924b9f9243ecc0caecd256: L1 PASS 4/4 stable; start stable, agrees (shipped bundle still fails 2/4: soft stack pitch).
- egoinfinity__Video_ba0295fc0962: L1 PASS 11/11 stable; start agrees.
=> they need the film re-export released (film agent / release agent), then L1 re-score.

## 2026-11-14T10:09Z REQUEST RELEASE: GX011212, 019fda41_t0135, GX011137 (GX011137: please confirm the precedent application)
Files: gs://rss-frozen1000-sync/scratch/tri2/<sid>/{FIX.md, DIFF.patch, staged_twin/, goal_used.json, results/}; toolkit doab_eval 9aaf819a / level1 a7e271c4.
- egoinfinity__GX011212_d29fc8bb7779: task = the staged user-approved task.json (winding_reel <= -13.5, fixes_staged, never accepted because
  its saved goal left the band unwound). New goal = L1 agent's wound-band goal (goal_used.json + band_goal.npy, 1 mm spiral on the reel,
  50 mm lead, pin 58.6 mm from case). L1 PASS 3/3 stable on shipped AND accepted film re-export; start agrees (both). Scene unchanged.
- openaoe__raw_019fda41-f89e-4750-ba87-3a523551ade6_seg_1__t0135: SCENE fix: front_panel_rack_snap mated pose (0,-.133,.0675) -> (0,-.138,.0695)
  in rack_base: the authored pose put the panel 3-4 mm into the base wall/rib boxes, 1 mm into every divider, tabs 1.5 mm into the counter
  (boxes have no slots); depenetration broke this snap + divider_1-3 snaps. Now 1.0 mm clear / 0.5 mm above counter. Re-exported with the
  film-reexport pipe exporter (settle 100, RSS_SOFT_UNCAP=off as the accepted re-export): staged_isaac/ (isaac_check ok strict).
  L1 PASS 9/9 stable (all 5 divider snaps + front snap snapped); start stable, 9/9 agree. Checks unchanged.
- egoinfinity__GX011137_55b8d7edeba0: both wrist-zone containments moved UNCHANGED to level2_checks_tri2 (worn on the intentionally absent
  wrists = held clause; no resting band can be 7 cm up in a non-colliding zone). Goal: bands resting on the counter. L1 PASS 2/2 stable,
  shipped + film re-export; start agrees. Alternative if you reject the precedent: DECISION to add wrist colliders (scene/task change).

## 2026-11-14T10:20Z DECISION: holoassist__R150-02Sep-Graphicscard (cable plugs not modelled)
Two defects. (1) Check: the 5 rear-cable distances use the cable name; doab_eval now reads a <name>_edge_body_<i> chain as its link MEAN,
but task notes define "a cable position is its first capsule center, where its rigid plug is mounted" (= <cable>_edge_body_0). That part
is a recordable check tweak (a = <cable>_edge_body_0). (2) Scene: nothing models the plug held in its socket. The inlet is 5.5 cm below the
tower top at the rear face; a free cable's plug end falls to the floor (L1: links move up to 0.35 m, stable=false), so no resting state has
the plug end within 4.5 cm of the inlet. Options: (a) add rss.plug mechanisms (cable end -> case/graphics-card ports) to the twin, a new
mechanism + task change [recommended; needs (1) too]; (b) treat "connected" as Level 2 (but L2 cannot hold 5 plugs either); (c) leave NOT VALID.
Not touched further.

## 2026-11-14T10:20Z REQUEST (evaluator/level1 + exporter owners): rod-cord plugs never form in Level 1 -- egoinfinity__raw_b1c4600e17c0
base_cord_plug / handset_cord_plug (rss.plug on a coiled_cord rod, state unplugged at start): the exporter writes the rod FixedJoint only
when the plug STARTS joined (usd_export._soft_join: "a separate one is the controller's to make, from params.soft"), and level1 does not
make it, so doab_eval measures them pose_only with nothing holding the end capsule: it is pushed out (32.9 mm / 119.7 deg). Also the
pose_only target is rel_pose with identity rotation while the capsule axis is local z: a correctly inserted cord reads ~90 deg off.
Needed: level1 (or mech_runtime) forms the rod plug joint from params.soft at the mated pose for a "plugged" goal, and the pose_only
comparison uses the patch-node frame/insert axis. base_fastener==seated (the other failure) already PASSES on the accepted film re-export.
Recommend: evaluator owner implements; then this scene needs only a re-score. Not touched further.

## 2026-11-14T10:20Z REQUEST (exporter / film owner): two scenes blocked on unexported mechanisms/materials
- openaoe__raw_019fd5ca-ad84-4aca-9e7f-9a88ceb0d69c_seg_2: 3 of 5 checks name clear_sleeve, an rss.bag (BagSpec, CANVAS-based film);
  manifest.unsupported "particles deformable (BagSpec): visual-only snapshot: 9" in both the shipped and the ACCEPTED film re-export; no prim.
- egoinfinity__8b05e381eb0b419486478931465e9359: elastic_band (band tension) is not exported ("mechanisms": []), so the 68 deg card fans it
  binds collapse flat (white bundles 73x104 mm vs 60x110 mm slots: best possible fraction 0.924 < 0.99) and mechanism_state(elastic_band)
  is unmeasurable. Same in the accepted film re-export. (fix queue: parked-exporter(band-tension), fixer6 gone.)

## 2026-11-14T10:20Z Not fixed, classified: d69e0064, raw_81aae (packed-bag family)
Both need a goal with items inside closed film pouches (the a1 isaac_pack goal tool, isaac_pack_new.py, is deployed on the fixes1x/1c/1g/1y
VMs, not here); raw_81aae's staged FIX (fixing agent 2, 11-12) says L1 cannot certify, awaits Level 2. Recommend the film-bag fixer that owns
isaac_pack runs them on the accepted film re-exports. 04e8f42b: see below when done.

## 2026-11-14T10:31Z REQUEST RELEASE: openaoe__raw_019ff662-516f-4a6e-be6d-ddc354a4af3f_seg_2 (scene fix + re-export)
gs://rss-frozen1000-sync/scratch/tri2/openaoe__raw_019ff662-516f-4a6e-be6d-ddc354a4af3f_seg_2/{FIX.md, DIFF.patch, staged_twin/scene.py, staged_twin/assets/fx_*.obj, staged_isaac/, goal_used.json, results/fix1}.
phone_base collision proxies remodelled (bay floor recessed 3.5 mm, 4.5 mm cover rebate, open screw wells through the solid wall boxes; visual
mesh unchanged), battery mated z .016->.0125, screw mated z .018->.0165 (heads were 1 mm proud; cover overlapped battery 3 mm + walls 4 mm).
Re-exported with the film-reexport pipe exporter (RSS_SOFT_UNCAP=near as the accepted re-export). L1 PASS 13/13 stable, no joint breaks
(3 screws seated, battery + cover snapped, both plugs plugged); start stable, 13/13 agree. Checks unchanged.

## 2026-11-14T10:31Z REQUEST DEPLOY: isaac_doab/level1.py (screw carriers judged with their screw, as seal strips) -- unblocks egoinfinity__Video_74b66f021ad0
Base md5 a7e271c4 (deployed 08:46Z) -> new 4fd26a03. Diff: gs://rss-frozen1000-sync/scratch/tri2/deploy_level1_carrier/level1_carrier.diff (+12 lines,
md5 217dce52; full file level1.py.new). Change: bodies listed as a screw mechanism's params.carrier.body (collider-less, gravity-off helper on
threaded_slide/turn) are excluded from bodies_moved_over_20mm_after_settle and reported in a new screw_carrier_motion_after_settle field
(same pattern as seal_strip_motion_after_settle). The screw and host themselves stay in the stability test.
Failing-then-passing: Video_74b66f, L1 agent goal, base: stable=False only because central_thread/leg_thread_1 carriers drift 86/20 mm
(checks 8/8 pass, every physical body <= 3.1 mm) -> new: pass=True stable=True 8/8, on the shipped bundle and on the accepted film re-export;
start unchanged (8/8 agree). before/after results in the same gs folder.
Comparison on affected scenes: scanned 946 of the 1057 from_gcp L1 results (carrier_scan.txt): 5 have carrier motion; only Video_74b66f
flips (carriers were its only movers); GX011415, Video_8e0ce819, z095, 019ff92a keep failing on other bodies/checks. The change can only
remove carrier bodies from the moved list, so no other verdict changes.
Owner: evaluator (evaluator2). Release note: Video_74b66f then needs only an L1 re-score; no scene change.

## 2026-11-14T10:51Z REQUEST RELEASE: egoinfinity__GX011477_0608310d2dd9 (task.json check edit only)
gs://rss-frozen1000-sync/scratch/tri2/egoinfinity__GX011477_0608310d2dd9/{FIX.md, DIFF.patch, check_ops.json, staged_twin/task.json, goal_used.json, results/fix5}
Change: held-by-robot grasp proxy distance(water_bottle, yam_bimanual, frame=right_tcp) moved UNCHANGED to level2_checks_tri2 (held-clause
precedent), not dropped. L1 (shipped bundle, L1 agent goal unchanged): PASS 3/3, stable, full pose map. Earlier "NOT VERIFIED" was only
twin_fix's pose map timing out at 900 s under load (rebuilt clean). Start: bottle-outside false (correct).

## 2026-11-14T10:51Z 019feb7b seg_1 (coordinator extra): scene is fine, re-score INFRA = run time, not a hang
openaoe__raw_019feb7b-3206-4b83-9ebc-d8a9a78ecc54_seg_1__t0000, shipped bundle + twin + L1 agent goal, current toolkit, no changes:
PASS 14/14, stable, finite, full pose map (no fallback). measure_start: checks false at start (correct).
Cost: twin_info pose-map scene build 736 s on this loaded VM (3600 light grain bodies + rods), level1 sim 98 s, ~14 min per L1 job
(+ measure_start). A re-score slot timeout under ~15-20 min, or a cold twin_info cache, explains "no result.json". Fix: run it with a
long job timeout, or pre-seed the cache: gs://.../scratch/tri2/openaoe__raw_019feb7b-3206-4b83-9ebc-d8a9a78ecc54_seg_1__t0000/twin_info.json (key_sha1 e247d412..., version 6, = shipped twin +
shipped isaac manifest; drop it in the twin dir as twin_info.json). Evidence: same folder results/base0/. Running the accepted film
re-export too (its cache key differs); will add.

## 2026-11-14T11:02Z REQUEST RELEASE: egoinfinity__04e8f42b17a84c1db7a5d2df6c342c88 (re-export with cloth self-collision + floor tweak)
gs://rss-frozen1000-sync/scratch/tri2/egoinfinity__04e8f42b17a84c1db7a5d2df6c342c88/{FIX.md, DIFF.patch, staged_twin/task.json, staged_isaac/, exporter/, results/}
Cause: each tag group is ONE multi-sheet cloth mesh; the source models cloth self-contact (vbd particle_enable_self_contact, RSS default on)
but the exporter never writes physxDeformableBody:selfCollision, so the sheets interpenetrate: stack 14.7 -> 4.1 mm in 2 s, batches sink
to the table (0.36 / 0.03). With selfCollision: stack holds 13 mm, batches rest on it.
Changes: (1) staged_isaac = twin_fix re-exported by the film pipe exporter + the self-collision patch below (6 cloth bodies get it);
(2) task.json minor region tweak: both containment z floors 0.746 -> 0.726 (9 mm under the as-built stack top as the original was under
the authored one; xy/top unchanged: a batch can only be in it lying on the stack). Goal = L1 agent's goal, unchanged.
L1: staged_isaac PASS 2/2 (1.0, 0.993) stable, full name map; also PASS on shipped and accepted-film-re-export bundles with selfCollision
added to the 3 tag meshes; measure_start stable, both checks false at start. Without selfCollision: FAIL.

## 2026-11-14T11:02Z REQUEST DEPLOY: film_reexport/pipe/rss_isaac_export/usd_export.py (cloth self-collision as the source models it)
Base md5 efc627af -> new 52d842ae. Diff gs://rss-frozen1000-sync/scratch/tri2/deploy_exporter_selfcoll/usd_export_selfcoll.diff (+20 lines),
full file usd_export.py.new. Change: _surface_deformable applies PhysxBaseDeformableBodyAPI + physxDeformableBody:selfCollision=True when the
source scene's cloth backend has particle_enable_self_contact (default True, as RoboSimStudio's newton particle_defaults); counter
cloth_self_collision in the manifest.
Failing-then-passing: 04e8f42b (above): base export FAIL 0.36/0.03 -> patched export PASS 2/2, stable.
Comparison: NOT run fleet-wide by me (only 04e8f42b; its 2 single-sheet sacks also get it and stay put: no bodies moved, stable). It
touches every scene with ClothSpec surface deformables. Recommend the exporter/film owner re-runs their rest/L1 verify on the cloth family
before deploying; I can run a named list here if given one.

## 2026-11-14T11:02Z 019feb7b seg_1: accepted film re-export also PASS; with a warm twin_info cache the job takes 2 min
Accepted film re-export (film_reexport/out/.../isaac) + shipped twin + L1 agent goal: PASS 14/14, stable, full name map, sim 95 s;
it reused the same twin_info.json (pose map built once, 736 s), so the whole L1 job took under 2 min. Evidence gs://rss-frozen1000-sync/scratch/tri2/openaoe__raw_019feb7b-3206-4b83-9ebc-d8a9a78ecc54_seg_1__t0000/results/base1_fr/.
Recommendation: re-score with the cache pre-seeded (gs://rss-frozen1000-sync/scratch/tri2/openaoe__raw_019feb7b-3206-4b83-9ebc-d8a9a78ecc54_seg_1__t0000/twin_info.json) or a job timeout >= 20 min. No scene/goal change needed.

## 2026-11-14T11:02Z tri2 milestone: list finished
All 58 + 019feb7b handled: delivered with REQUEST RELEASE (GX011103, GX015699, EM1-0310, 019fea70_t0156, GX011212, 019fda41_t0135,
GX011137, 019ff662, GX011477, 04e8f42b), resolved by the accepted film re-export (ea83fcee, Video_ba0295), DEPLOY requests (level1 carrier
-> Video_74b66f; exporter cloth selfCollision -> 04e8f42b), re-score only (019feb7b), DECISION/REQUEST to other owners (R150, raw_b1c4600e,
019fd5ca, 8b05e381, d69e0064, raw_81aae), ACCEPTED staged fixes awaiting release (26) and live-owner scenes classified only (see 09:14Z table).
Nothing running. Waiting only on others (releases, deploys, owners); ending the session.

## 2026-11-14T19:25Z exporter selfCollision: rebased on live c3dacc18, cloth-family comparison running
Rebased onto rss_real2sim_pipeline usd_export.py c3dacc18 -> cb476c1d (diff deliver/exporter_selfcoll_live/usd_export_selfcoll.diff).
Scope narrowed after a first result: VBD sheets (cloth, paper, tape) only, from the scene's particle_enable_self_contact (on in every
frozen twin and by default). Bags excluded: raw_d99d2ae245c9's two-layer sleeve (layers settled 0.1 mm apart) moved 50 mm at rest with
self-collision (L1 still 9/9); bag self-contact needs its own filter/offset model, not in this deploy.
Comparison: 16 scenes (04e8f42b + 15 covering cloth/bag/paper/tape x film_into/folded/rest), base = c3dacc18+film soft_contact.patch
vs +selfcoll, export + isaac_check rest + L1 each. ETA ~2 h. REQUEST DEPLOY follows with results.

## 2026-11-14T20:38Z REQUEST: upload isaac_pack_new.py (for d69e0064, raw_81aae)
Not on the bucket (only ledger entries). Please have someone on fixes1x/1c/1g/1y upload the live isaac_pack_new.py (ledger new md5 31400aa0,
fixer1al 06:08Z) plus any helper it imports and its usage line to gs://rss-frozen1000-sync/scratch/tri2/isaac_pack/. Meanwhile I stage my
release scenes and start R150 (plug mechanisms).

## 2026-11-14T20:45Z REQUEST RELEASE: 9 tri2 fixes staged in fixes_staged (format of fixer4e entries)
Dirs (gs://rss-frozen1000-sync/fixes_staged/<dir>/, each with ACCEPTED, VERIFY.json incl. base_twin_scene_sha256, FIX.md, DIFF.patch,
goal_used.json, staged_twin/, results/after/{level1,start}; scene fixes also staged_isaac/):
- caryx__EM1-0310__tri2 (task.json) L1 3/3
- egoinfinity__GX011103_e02b3d733f7c__tri2 (task.json) L1 30/30
- egoinfinity__GX011137_55b8d7edeba0__tri2 (task.json, held precedent confirmed) L1 2/2
- egoinfinity__GX011212_d29fc8bb7779__tri2 (goal + band_goal.npy on the user-approved staged task) L1 3/3
- egoinfinity__GX011477_0608310d2dd9__tri2 (task.json) L1 3/3
- egoinfinity__GX015699_8211947d119a__tri2 (task.json, region tweak) L1 2/2
- openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156__tri2 (task.json) L1 1/1
- openaoe__raw_019fda41-f89e-4750-ba87-3a523551ade6_seg_1__t0135__tri2 (scene.py + re-export, film pipe efc627af) L1 9/9
- openaoe__raw_019ff662-516f-4a6e-be6d-ddc354a4af3f_seg_2__tri2 (scene.py + re-export, film pipe efc627af) L1 13/13
All L1 evidence on the live toolkit (level1 38e81019, doab_eval 9aaf819a, measure_start 85838bd0), all stable, no joint breaks.
Suffix __tri2 because GX011212 and 019fea70 already have older non-ACCEPTED dirs under the bare sid. Task-only fixes have no
staged_isaac (shipped bundle); GX011103/GX011137/GX011212/GX015699 also pass on their ACCEPTED film re-exports (results/fix1_fr).
04e8f42b follows once its exporter-candidate re-export L1 finishes.

## 2026-11-14T20:56Z REQUEST DEPLOY: rss_real2sim_pipeline/rss_isaac_export/usd_export.py (cloth/paper/tape self-collision)
Base live c3dacc18 -> new cb476c1d. gs://rss-frozen1000-sync/scratch/tri2/deploy_exporter_selfcoll_live/: usd_export_selfcoll.diff,
usd_export.py.cb476c1d, test_sheet_self_collision.py, test_on_base_FAIL.txt / test_on_new_PASS.txt, comparison_16.txt, reexport_list.txt.
User summary: thin sheets (cloth, paper, tape) now keep colliding with themselves in Isaac, as they do in the source sim. Before, a stack of
sheets in one mesh (04e8f42b's tag stacks) or a folded sheet passed through itself and collapsed. Bags are deliberately left as they are.
Change: VBD sheets get physxDeformableBody:selfCollision when the scene's particle_enable_self_contact is on (on in every frozen twin and by
default). Bags excluded (counter bag_self_contact_not_exported): d99d2ae's settled 0.1 mm sleeve layers jumped 50 mm with it.
Test (04e8f42b export): base exit 1 (0 of 4 sheets self-collide), new exit 0 (4/4; the 2 bags unchanged).
Comparison, 16 scenes (cloth/bag/paper/tape x priority 1-3, base = c3dacc18 + film soft_contact.patch vs + selfcoll, re-export + isaac_check
+ L1 each): 04e8f42b fail -> PASS (1.0/0.993); 13 same verdict (12 PASS, 019fd5b1 1/2 both, fb51a9f7 0/25 both: bag family, unrelated);
6489ab82 8/9 on the first new run (pin_2 0.065 vs <0.06) but 9/9 on a repeat of both base and new (borderline noise). isaac_check strict ok on all.
Re-export list (film pipe l4j): 444 film-family scenes with a cloth/paper/tape sheet (reexport_list.txt; 282 prio 3, 129 prio 2, 33 prio 1).

## 2026-11-14T20:56Z REQUEST RELEASE: egoinfinity__04e8f42b17a84c1db7a5d2df6c342c88__tri2
fixes_staged/egoinfinity__04e8f42b17a84c1db7a5d2df6c342c88__tri2: staged_isaac = re-export with the deploy-candidate exporter above
(c3dacc18 + film soft_contact + selfcoll), task.json batch-region floor tweak (0.726). L1 PASS 2/2 stable on the L1 goal (1.0/0.993) and on
a second goal (1.0/0.997); same exporter without selfcoll fails (0.50/0.04). Release this together with (or after) the exporter deploy.

## 2026-11-14T21:00Z REQUEST RELEASE: holoassist__R150-02Sep-Graphicscard__tri2 (user-approved plugs, option a)
fixes_staged/holoassist__R150-02Sep-Graphicscard__tri2 (scene.py + task.json + re-export, film pipe efc627af; FIX.md, mkgoal_r150.py).
Scene: 5 rss.plug (power -> case IEC inlet, display -> graphics-card bracket, network/usb/peripheral -> case rear sockets), built
unplugged as filmed, with mated poses and pull-out forces (15-50 N). To build them, the rods now run on MuJoCo as the stock rod's ball-joint
capsule chain (VBD cannot host a weld; same RodSpec values). Check tweak: 5 cable distances a=<cable>_edge_body_0 (task notes' definition).
Goal: plugged, cables hanging to the carpet, then relaxed by 8 s of L1 physics (also settles the unanchored internal_black_wire on the
case floor; it fell 0.3 m in every earlier run). L1 10/10 stable (worst 4.9 mm), no joint breaks, repeat identical; start agrees.

## 2026-11-14T21:22Z DECISION: egoinfinity__d69e00640c1d4d86b4efa53fa4e626a3 (packed pouches) -- 29/30, seal_05 export gap
Goal built with isaac_pack (copy b03982aa from gs film_reexport/fixer1g/_work/code; the live 31400aa0 was never uploaded) on the ACCEPTED
film re-export, L1 inside on the live toolkit. Needed: bag poses (rigid fit start -> L1 agent's pouch shapes), the L1 goal's seal-strip
poses dropped (apply_goal moved them twice and flung the bags), and pouches 5/6 laid across the 1-2 / 3-4 pairs (6 flat pouches do not fit
the bin region; stacked straight, the thin refills sank through two films). Result pack6: gate PASS, L1 29/30 stable, every item
contained, seals 1-4 and 6 closed. seal_05 breaks (1.5 N) in every layout tried (4 variants). Cause in the export: seal_05's mated
strip gaps are 0.6 / 3.3 / 4.1 mm (the other five seals 0-1.3 mm): it was captured from pouch_05 on the supply pile, mouth not flat.
Options: (a) re-export with seal_05 mated from a flat mouth (film/exporter owner), then re-run this goal (1 min); (b) seal_05 closed ->
Level 2 per the seals-that-won't-close precedent; (c) leave NOT VALID. Recommend (a), fallback (b).
Files: gs://rss-frozen1000-sync/scratch/tri2/egoinfinity__d69e00640c1d4d86b4efa53fa4e626a3/ (pack6/goal.json + pouch npys, pack_cfg4.json,
goal_in_nostrips.json, the tool copy). Not staged.

## 2026-11-14T21:22Z egoinfinity__raw_81aae0002258: not fixed (upright filled pouch)
The goal is a pouch standing upright against the box with 11 items inside. isaac_pack only drapes bags lying flat (it refuses a bag
whose normal is not up), and the prior staged fix (11-12) already said L1 cannot certify it. Needs its own standing-bag drape. Left as
classified; no change.

## 2026-11-14T21:22Z tri2 milestone: session 4 finished
Staged in fixes_staged (all with REQUEST RELEASE above): 11 dirs = the 10 earlier release scenes (__tri2 suffix) + R150 (user-approved plugs).
REQUEST DEPLOY: exporter selfcoll (cb476c1d on live c3dacc18), 444-scene re-export list. DECISION: d69e0064 (29/30, seal_05 gap).
raw_81aae: not fixable with the flat-bag tool. Note: the 20:39Z pool rule arrived mid-session; my L1 re-scores were short local runs.
No processes of mine running (queue daemon stopped).

## 2026-11-14T21:22Z WAITING: release of the 11 staged dirs, exporter selfcoll deploy, d69e0064 decision (since 2026-11-14T21:22Z)

## 2026-11-14T23:22Z REQUEST RELEASE: 2 restaged dirs (019feb95 t0275, 019ff662 seg_2)
1. fixes_staged/openaoe__raw_019feb95-354e-4a98-94d3-a0ebcebf02b2_seg_1__t0275__tri2/ (this replaces fixer1n's dir without the suffix, which the gate refused).
   The scene was re-released after fixer1n staged it, so scene.usda went from 6b9b2ce7 to ad4beee6 (the copy in to_gcp/doability/<sid>/isaac and film_reexport/out).
   The fix is unchanged: only staged_twin/task.json changes. The seal check moves to level2_checks (seals that won't close go to Level 2).
   The file is byte-identical to fixer1n's (2facafab), and its diff applies exactly to the current base task.json (a758f059). scene.py is unchanged, so it is not shipped.
   L1 on the current bundle with the live toolkit (level1 a4b32b18, doab_eval 6cb7a08e): PASS 4/4, stable. VERIFY.scene_usda_md5 = ad4beee6.
2. fixes_staged/openaoe__raw_019ff662-516f-4a6e-be6d-ddc354a4af3f_seg_2__tri2/ (this overwrites my 20:4x staging). It had the same mismatch.
   The base was re-released after I staged it: 877b5554 became 0cf20f0e (crease re-export, pipe 73c4e201).
   I re-exported my same twin fix with the current film toolkit filmtk_8c9736be (pipe e6f40d99, RSS_SOFT_UNCAP=near). The new export keeps the released crease attributes (12) and the screw stiffening (3).
   staged_isaac/scene.usda is c6dc8ab7. isaac_check ok (strict). L1 PASS 13/13, stable, no joint breaks.
   Also fixed: the earlier staging left out the 18 new collision-proxy assets (staged_twin/assets/fx_*.obj) that scene.py references. They are now shipped and listed in the DIFF.
Other 9 of my staged dirs: VERIFY base scene.usda == current to_gcp/film_reexport md5 (work/restage_check.txt). No restage needed.
Caveat: I can't see the NAS, so I used the to_gcp copy as the released version. If the gate's NAS md5 for these differs from ad4beee6 / 0cf20f0e, please upload the NAS isaac/ to scratch/tri2/<sid>/.
Note: t0275 is still on the film fleet's wait_selfcoll/wait_crease lists. If it is re-exported after release, this check has to be redone.

## 2026-11-15T03:55Z REQUEST RELEASE: 12 tri2 dirs, DIFF.patch paths fixed (inbox 23:36)
All 12 fixes_staged/*__tri2/DIFF.patch now name the changed files as staged_twin/<file>. Before, t0275 and 019ff662 used staged_twin_tmp/, 10 dirs used twin_fix/, and 019ff662's new assets used twin/. Only DIFF.patch was re-uploaded; the fixes themselves did not change.
Re-verified each dir: every +++ path exists in the dir, and `patch -p1` on the base twin gives files byte-identical to staged_twin/.
Dirs: caryx__EM1-0310, egoinfinity__04e8f42b17a84c1db7a5d2df6c342c88, egoinfinity__GX011103_e02b3d733f7c, egoinfinity__GX011137_55b8d7edeba0, egoinfinity__GX011212_d29fc8bb7779, egoinfinity__GX011477_0608310d2dd9, egoinfinity__GX015699_8211947d119a, holoassist__R150-02Sep-Graphicscard, openaoe__raw_019fda41-f89e-4750-ba87-3a523551ade6_seg_1__t0135, openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156, openaoe__raw_019feb95-354e-4a98-94d3-a0ebcebf02b2_seg_1__t0275, openaoe__raw_019ff662-516f-4a6e-be6d-ddc354a4af3f_seg_2 (each with the __tri2 suffix). Release only the ones not yet released.

## 2026-11-15T04:10Z pass 2 triage (82 + 019ff200 t0125): buckets
Sorry, I started late: session 6 began at 03:47Z. The inbox items 23:36 (DIFF paths, done 03:55Z) and 03:05 (d69e seal_05) are handled too.
- Live owners, classified only (23): f7c film 0ebed0ea b9f27076 39fc7ea2 45867f5c 6dd5c6df 77a9ce61 91ab9c25 b0d62d1d cb12f671 GX011507 019fd5ca 019ff5d7, f7c tape GX011526; f7e 898c69ae GX011574 8b05e381; f7d GX011519 GX011127 GX011128 (volbind); crease (film) GX011116 raw_7543; tri1 raw_b1c4600e; human_review c1bce19b.
- Mine from pass 1, already staged and waiting for release (11): GX011477 EM1-0310 04e8f42b GX011103 GX011137 GX011212 GX015699 R150 019fda41 019fea70_t0156 019ff662.
- ACCEPTED fixes_staged dirs by other agents, waiting for release (28): 26552dad 5c4a7756 GX011440(+__fixer6b) 0ead91b2 2dc16d71 3cf90ff9__tri1 7ea35b0d 85eb8669__tri1 8c34603b GX011138 GX011603(__tri1) c03acad4 019fd4de__tri1 019fdbd0 019ff0a1 019ff5a6_seg_4__tri1 162251_seg_81, plus eval_1/eval_4/535f7809/raw_830e9248: 1e6e342c 535f7809 7b2a8919 7ef6ee90 8686c06e b646bcb9 c780c43d d7a10590 e77b8baf raw_830e9248.
  For the first 17, VERIFY.scene_usda_md5 == the current to_gcp scene.usda. The last 10 have no to_gcp copy, so I couldn't check them.
  The re-score service already shows GX011603 (02:02Z), 019fd4de (02:19Z) and 019ff5a6 seg_4 (02:07Z) as L1 PASS.
- STALE staged dirs: VERIFY.scene_usda_md5 != the current to_gcp (and film_reexport/out) scene.usda, so the gate will refuse them like t0275.
  019ffb05 (fixer1i, 18a3 vs 2302): I am restaging it.
  8435c2a2__tri1 (a692 vs 5215).
  de811901 (fixer1c packed goal on 7283; to_gcp 720d, film out aebb): needs a re-pack on the released bundle. Which one is released?
  GX011415__f7d (b68e vs to_gcp 83b2 / film out 7810).
  GX011112 (VERIFY has no md5; to_gcp ed69).
  Owners please check. I can re-pack de811901 if you tell me which bundle is released.
- Export-mechanism families, not check issues:
  peelable tape exported as a permanent VtxXform weld: raw_3696cdb0, 019fd9b5 (and GX011112). This belongs to the f7c tape/adhesion owner.
  Screws: Video_8e0ce819 (screw joints break; in claims_screw).
  Volume snap: 84d6a129 (TPU outer case), volbind-pending.
  Crease springback: 019ff92a, in claims_crease. Its 2 unmeasurable check args (`point`, landmark `lowest`) are fixable in task.json, but the carton closure still needs the crease export.
- Mine in pass 2: GX011587, EM1-0728 (staged, below), 019fe5b7, 019fd5b1, 019ffdd5, 019ffb05 restage, 019ff200 t0125, d69e0064 (running). DECISIONs follow for 45889e3c, ea83fcee and fc14daef. raw_81aae: as reported in pass 1.

## 2026-11-15T04:14Z DECISION: 3 pass-2 check problems that need a task/evaluator ruling (I've moved on)
1. egoinfinity__45889e3c (drill press): the only check is mechanism_state(drill_press) == "powered_off_after_machining". It is a history clause (power on, bore, retract, off), and the scene has no drill_press mechanism.
   (a) Move it unchanged to Level 2 (history precedent). L1 then has no checks, so the scene becomes L2-only / not applicable at L1.
   (b) Also add a static L1 check from final_state, e.g. "workpiece remains clamped upright". That is a task change.
   I recommend (a). Tell me if (a) counts as "valid at L1"; if so I'll stage it.
2. egoinfinity__ea83fcee (phone-case stack): checks 3 and 4 both require a case within 0.02 m of prepaired_03_02_rim. The upper of two stacked cases is two pitches up: about 18 mm in reality, 26-31 mm in Isaac because of contact offsets. The top case's liner also ends 5.6 mm from its shell, over the 4 mm limit.
   (a) Measure the upper case against the case below it (same 0.02 m). This is a check-reference tweak that keeps "stacked".
   (b) Raise the 0.02 m limit to 0.03 m (2 pitches).
   (c) Leave as a known L1 failure.
   I recommend (a). It still needs a goal fit for the top liner.
3. egoinfinity__fc14daef (10 craft mailers): all 30 checks use a_component/b_component (connected components of the single deformable "mailers"), and doab_eval refuses them. Either
   (a) doab_eval gets component support (evaluator deploy), or
   (b) the twin splits mailers into 10 deformables (twin change plus re-export).
   I recommend (a), via the evaluator owner. I'm not touching it.

## 2026-11-15T04:22Z REQUEST RELEASE: pass-2 batch 1 (2 dirs, task.json only)
1. fixes_staged/caryx__EM1-0728__tri2. Check-arg fix: height(lid, tabletop, reference=top_surface) was unmeasurable; the `reference` arg is removed.
   The task notes define the check as the lid origin above the tabletop top, which is exactly what doab_eval height(a, support b) reads. Threshold unchanged.
   L1 on the current to_gcp bundle with the previous goal: PASS 4/4, stable, 0/4 checks hold at start (job pool, level1 a4b32b18 / doab_eval 6cb7a08e).
2. fixes_staged/egoinfinity__GX011587_6676c1ea21bf__tri2. History clauses: 5 x mechanism_state(washer_i) == stamped_and_ejected moved unchanged to level2_checks_tri2.
   L1 keeps the 5 containment checks. L1 on the current bundle with the previous goal: PASS 5/5, stable, 0/5 checks hold at start.

## 2026-11-15T04:28Z d69e0064: the flat-mouth seal_05 re-export (92d1060b) does NOT work with my packed goal (please tell the film agent: don't publish it for this goal)
- My pack6 goal (scratch/tri2/<d69e>/pack6, packed on the ACCEPTED re-export 6383da10) run on 92d1060b gives L1 17/30, stable. deformable_goal_ok is False: the goal film points no longer fit the new rest shape. seal_03 and seal_05 joints break, and holders/refills read 0.0.
- Re-packing with the pack tool (isaac_pack b03982aa, cfg4) on 92d1060b fails the gate: film points are inside holder_01/03/04/02 and refill_10.
- Next step (precedent from your 03:05Z note): seal_05 'closed' moves unchanged to Level 2. L1 runs pack6 on the ACCEPTED film re-export 6383da10 (= film_reexport/out); there, 29/30 passed and only seal_05 failed. That run is going now; if it passes I'll stage it.

## 2026-11-15T04:24Z REQUEST RELEASE: pass-2 batch 2 (3 dirs)
1. fixes_staged/openaoe__raw_019fd5b1-d047-4cb1-8ab7-539b5f27d7f9_seg_2__t0265__tri2 (task.json + new goal).
   Change: distance(adhesive_strip, white_string) now uses b = white_string_edge_body_0. The task notes say "first capsule centre"; the bare name read the family mean at the ellipse centre. Same rule as the R150 precedent.
   Goal: strip deformable_points over the string start end.
   L1: PASS 2/2, stable, 0/2 checks hold at start (job pool, live toolkit).
2. fixes_staged/egoinfinity__d69e00640c1d4d86b4efa53fa4e626a3__tri2 (task.json + packed goal + staged_isaac = the ACCEPTED film re-export 6383da10, i.e. film_reexport/out, unchanged).
   Task: seal_05 closed -> level2_checks_tri2, per the seal precedent and the coordinator's 03:05Z ruling.
   Goal: isaac_pack b03982aa cfg4 (pack6), gate passed.
   L1: PASS 29/29, stable, deformable goal ok. The only joint breaks are seal_05's own closed joints.
   If the released d69e scene.usda is not 6383da10, tell me: the packed goal only fits this bundle.
3. fixes_staged/openaoe__raw_019ffb05-efde-4423-83b2-4f0d5cf39cb2_seg_1__t0000__tri2. Restage of fixer1i's ACCEPTED held-clause fix on the current bundle 2302e7f2; the old dir had 18a39c37.
   staged task.json is byte-identical to fixer1i's. L1: PASS 1/1, stable.

## 2026-11-15T04:3xZ REQUEST RELEASE: pass-2 batch 3 (2 dirs, task.json only, + goal files)
1. fixes_staged/openaoe__raw_019ffdd5-92ec-46aa-9205-9e3f86f5b2d4_seg_4__tri2.
   Change: a_feature=sleeve_centroid is removed from the 2 placement checks. It is twin-only; the notes define the measure as the carton centroid, which is what doab_eval reads.
   Goal: active_carton gets the right carton's fold shape (Kabsch-placed), so its flap closes at 6.79 mm against the 8 mm limit.
   L1: PASS 16/16, stable, 0/16 checks hold at start.
2. fixes_staged/openaoe__raw_019fe5b7-c6c8-4c55-8432-31958e37b003_seg_3__t0251__tri2.
   Change: the 6 stem_seat regions are written inline in the keyboard's body frame. It is the same physical box; scene.py authored it translation-only for the flipped keyboard, and doab_eval's full-pose frame convention mirrored it onto the empty side. Minor region tweak; thresholds unchanged.
   Goal: previous goal. L1: PASS 12/12, stable, 0/12 checks hold at start.
   Note: this scene is on the film volbind claim list, so a later re-export would need a re-check.
DECISION follow-up for 45889e3c: with its only check at L2, L1 returns pass=False with an empty check list. So option (a) leaves it NOT_VALID at L1 unless "no L1 checks" is scored as N/A. It needs your ruling, or option (b).

## 2026-11-15T04:35Z 019ff200 seg_5 t0125 (INFRA, inbox 02:03): cause found
L1's pose-map pass (doab_eval -> twin_info.py: RSS build of scene.py, then sim.run(100)) takes more than 40 minutes on this scene. The build has 2473 joint coords; the log says "LM cholesky tile overflows shared memory; cartesian tracking runs the FD solver instead", and MuJoCo hits its solver-iteration limit every step. It runs at 100% of one core.
On this VM it was still building at the 2400 s limit (DOAB_POSE_MAP_TIMEOUT_S). Then a 900 s retry on the next run, plus Isaac time: the re-score job's budget runs out before level1_result.json is written.
With the old 60 s cap (11-14 14:52Z) it produced a result: checks 3/3, stable, but "NOT VERIFIED: name map degraded" (pin/socket resolved by alias).
Fix in progress (no evaluator change): a standalone twin_info build with no time limit is running. If it finishes, its twin_info.json can be shipped as the cached map next to the twin, as for 019feb7b, and L1 then takes minutes.
If it doesn't finish within ~2 h, this needs an evaluator option, e.g. a pose map without the 100-step settle. I'll report.

## 2026-11-15T04:5xZ d69e0064 VERIFY: goal md5s added (inbox 04:46)
Run fix_s05l2 loaded runs/<d69e>/goal_pack6.json; l1.log shows `--goal goal_pack6.json`, with the npys from the same run dir.
md5s: goal 6daacf9b0dc77c4ad0617b7eef4f3bf1; pouch_01..06 2377d246 9cf8b518 86783b9a e064d82c bc53a7ae 7e8a7545. All identical to the staged goal_used.json and npys.
They are now in fixes_staged/egoinfinity__d69e00640c1d4d86b4efa53fa4e626a3__tri2/VERIFY.json under level1/L1_after as goal_md5, goal_npy_md5 and goal_source.
I did the same for my other 6 pass-2 dirs: EM1-0728, GX011587, 019fd5b1, 019ffb05, 019ffdd5, 019fe5b7. For pool runs, the md5 is taken from the job's input tarball goal.json, i.e. the file the runner loaded. All match the staged copies. VERIFY files I write from now on carry goal md5s.

## 2026-11-15T05:25Z pass-2 split (inbox 05:02): my half checked, tri3-half items I already started
- My 41 (pass2_tri2.csv): all classified in my 04:10Z triage. Nothing new to fix:
  mine staged: GX011477 GX011587 EM1-0310 EM1-0728 04e8f42b GX011103; staged by others: 26552dad 5c4a7756 0ead91b2 2dc16d71 3cf90ff9 7ea35b0d 85eb8669 8c34603b GX011440 + eval_1/eval_4/535f7809 set (1e6e342c 535f7809 7b2a8919 7ef6ee90 8686c06e b646bcb9 c780c43d d7a10590 e77b8baf);
  live owners: 0ebed0ea b9f27076 39fc7ea2 45867f5c 6dd5c6df 77a9ce61 91ab9c25 GX011507 (f7c), 898c69ae GX011574 8b05e381 (f7e), GX011519 (f7d), c1bce19b (human_review);
  export families: 84d6a129 (volbind-pending), GX011112 (tape weld + stale staged dir); stale staged 8435c2a2__tri1 (tri1);
  open DECISION: 45889e3c (04:14Z item 1).
- tri3-half scenes I already worked (for tri3, don't redo): STAGED 019fd5b1 019fe5b7 019ffdd5 019ffb05(restage) d69e0064, plus pass-1 019fda41 019fea70_t0156 019ff662 GX011137 GX011212 GX015699 R150 t0275.
  Mine in progress: 019ff200 seg_5 t0125 (standalone pose map, 55 min so far, GPU 100%); I finish it.
  DECISIONs already posted for ea83fcee and fc14daef (04:14Z), de811901 bundle question (04:10Z): tri3 can take them over from here.

## 2026-11-15T05:26Z 019ff200 seg_5 t0125 (INFRA, inbox 02:03): L1 PASS with a full name map; needs the cached pose map or a longer limit in the re-score
- The standalone pose-map build (twin_info.py dd087855, no limit) finished in 52 min (04:30-05:22Z): 352 names pose-matched, pin -> part_2, socket -> part. One issue: white_box body 16 has nothing within 2 mm. No check uses white_box.
- L1 on this VM with that map cached as twin/twin_info.json (md5 5a9602ad, key_sha1 matches the twin): pass=True, checks 3/3, stable, finite. There is no "NOT VERIFIED" line, so the name map is not degraded. Toolkit: level1 91b54a6f, doab_eval 3bd43550. Bundle: to_gcp isaac scene.usda c5a25e33. Goal: prior L1 goal.json a670ab31. L1 itself took about 10 s of sim once the map was cached.
- No twin, task or goal change, so there is nothing to stage in fixes_staged. Files: gs://rss-frozen1000-sync/scratch/tri2/openaoe__raw_019ff200-9d7a-46e8-a561-9bfdc9c5be62_seg_5__t0125/{twin_info.json, twin_info_build.log, base1/level1_result.json, base1/l1.log}.
- REQUEST (re-score owner), pick one:
  (a) Put that twin_info.json next to the twin in the re-score job as the cache (doab_eval loads it when key_sha1/version match). This is the 019feb7b precedent, and I recommend it.
  (b) Re-score it with DOAB_POSE_MAP_TIMEOUT_S >= 3600 and a job budget of at least 75 min.

## 2026-11-15T05:27Z WAITING: release of the staged tri2 dirs (batches up to 04:3xZ); re-score of 019ff200 t0125 with the cached map (05:26Z REQUEST); DECISION 45889e3c (04:14Z) (since 2026-11-15T05:27Z)
Every scene in my pass-2 half is fixed, staged, or classified. I have no processes running.

## 2026-11-15T05:33Z DIFF format check (inbox 05:32): all 19 tri2 staged dirs already comply
- Checked DIFF.patch in all 19 fixes_staged/*__tri2 dirs: every header is `--- twin/<file>` -> `+++ staged_twin/<file>` (new files `--- /dev/null`), with no 'diff -r', 'Only in' or binary lines. Each patch dry-run applies cleanly (patch -p0) to the base twin. Nothing restaged.
- I have done no kit publishes (publish_fix.sh), so the base_fixes_staged_dir rule doesn't apply to me yet. It will be set on any future publish.
- Still waiting on the items in my 05:27Z WAITING header.

## 2026-11-15T05:36Z 45889e3c / ea83fcee marked after-release (user) (inbox 05:34)
Both marked 'after-release (user)' and skipped. Neither has a tri2 fixes_staged dir, so there is nothing to withdraw. My 04:14Z DECISIONs on them are withdrawn.
No PIDs running. The 05:27Z WAITING still applies, minus the 45889e3c DECISION.

## 2026-11-15T12:20Z kit v3 (inbox 12:00): 14 publishes posted to the pool, 5 non-film dirs completed by hand
- All 19 tri2 fixes_staged dirs passed KIT_CHECK_ONLY except the 5 non-film scenes (the kit refuses them: no film_reexport/src). Two fixes were needed first:
  019fda41 and 019ff662 had a partial staged_twin/ (only the changed files), so the kit refused them. I uploaded the unchanged twin files (incl. task.json) so staged_twin/ is now the complete fixed twin. 04e8f42b's local twin had a stray pm_fail.log; I published from a clean copy.
- 14 kit v3 publish jobs are in the pool (prio 2, Runner: bash, publish_fix.sh 74a5553d unchanged except the work dir is moved into the job dir, same as tri1's job): EM1-0728 04e8f42b d69e0064 GX011103 GX011137 GX011212 GX015699 019fd5b1 019fe5b7 t0275 019ffb05 019ffdd5 019fda41 019ff662.
  d69e0064, t0275, 019ffb05 and 04e8f42b are on wait_live (the paired-goal hold). The paired goal is the goal_used.json in my own staging dir, so I set PUBLISH_PAIRED_OK='tri2 = fixer of the paired goal'. If someone else's goal is also paired with these bundles, tell me and I will cancel those jobs.
- Non-film (no kit): EM1-0310, GX011477, R150 and 019fea70 now have level1 goal_md5 in VERIFY.json. Each md5 comes from the goal file the run itself loaded and matches goal_used.json. GX011587 already had it. R150 changes the twin but is not a film scene, so it stays with its staged_isaac export (scene.usda 48fdf2e4).

## 2026-11-15T13:40Z claims written (inbox 13:25)
- tri2 claims created in scratch/triage/claims/ for the 7 pass-2 scenes I staged: EM1-0728, GX011587, 019fd5b1 t0265, d69e0064, 019ffb05 t0000, 019ffdd5 seg_4, 019fe5b7 t0251.
- Already claimed by others, so I skipped them: 019ff200 t0125 (tri3; my L1 PASS evidence is still in scratch/tri2/), 45889e3c and ea83fcee (tri1, after-release), fc14daef (tri3).

## 2026-11-15T13:40Z REQUEST RELEASE: kit v3 completed tri2 dirs (18)
- 13 kit v3 publishes finished (publish_fix.sh 74a5553d). Each one: verdict PASS, L1 on the published bundle pass+stable, no joint breaks, nothing unmeasurable, goal md5 recorded. The kit rewrote VERIFY.json and DIFF.patch in each staging dir.
  Each line: fixes_staged dir (all suffixed __tri2) -> film_reexport/out scene.usda md5, checks
  caryx__EM1-0728 c9af0273 4/4 | egoinfinity__04e8f42b17a84c1db7a5d2df6c342c88 f31c458e 2/2 | egoinfinity__GX011103_e02b3d733f7c ef224a7c 30/30 |
  egoinfinity__GX011137_55b8d7edeba0 efe7ae67 2/2 | egoinfinity__GX011212_d29fc8bb7779 4e202867 3/3 | egoinfinity__GX015699_8211947d119a 85eb216f 2/2 |
  openaoe__raw_019fd5b1-d047-4cb1-8ab7-539b5f27d7f9_seg_2__t0265 232c52b0 2/2 | openaoe__raw_019fe5b7-c6c8-4c55-8432-31958e37b003_seg_3__t0251 0d67d8c3 12/12 |
  openaoe__raw_019feb95-354e-4a98-94d3-a0ebcebf02b2_seg_1__t0275 17f5d371 4/4 | openaoe__raw_019ffb05-efde-4423-83b2-4f0d5cf39cb2_seg_1__t0000 89f9c783 1/1 |
  openaoe__raw_019ffdd5-92ec-46aa-9205-9e3f86f5b2d4_seg_4 f4591f4c 16/16 | openaoe__raw_019fda41-f89e-4750-ba87-3a523551ade6_seg_1__t0135 966d42e9 9/9 |
  openaoe__raw_019ff662-516f-4a6e-be6d-ddc354a4af3f_seg_2 e7b1ce3c 13/13
- 5 non-film dirs, completed by hand at 12:20Z (goal md5 now in VERIFY): caryx__EM1-0310__tri2, egoinfinity__GX011477_0608310d2dd9__tri2, egoinfinity__GX011587_6676c1ea21bf__tri2, holoassist__R150-02Sep-Graphicscard__tri2, openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156__tri2.
- Still running: d69e0064 (pool job kit3_21487b, claimed 12:18Z). It gets its own release line when it finishes.

## 2026-11-15T15:20Z ef6fe8df bag_bin fix (inbox 14:43): staged; REQUEST film override FR_SETTLE=0 + kit publish
- Fix (geometry only): scene.py tray("bag_bin") x .055 -> .095 (+40 mm), spare_bag inside it .05 -> .09. Bag, adhesive_strip and liner now rest
  on the worktop beside the bin; bin floor and end wall 9.5 mm clear (Isaac: bin x 0.585-0.805, strip x <= 0.5755). Goal/checks unchanged.
- Problem found: once the strip is free, the 100-step RSS export settle diverges. Either rss.stick (flap_carrier_bond OR liner_adhesion) on the
  2 g free rigid strip flips it 180 deg in 2-4 steps; without the sticks it rests still; hold 0.1/5 only delays it; strip on top of the lip is worse.
  The released twin was stable only because the static floor enclosed the strip. The exporter then resets escaped bodies and exports liner_adhesion
  as 'peeled': not shippable. Repro: gs://rss-frozen1000-sync/scratch/tri2/<sid>/diag/ (probe_ef6f.py, scene_<variant>.py, probe_*.txt). For the RSS owner.
- --settle 0 export (as built, precedent 0ebed0ea FR_SETTLE=0): all mechanisms stuck at export, isaac_check ok; L1 9/9 PASS stable on prev goal
  b791165b (released bundle: also 9/9; worst rest motion 0.85 mm vs 3.25 mm). Staged: gs://rss-frozen1000-sync/fixes_staged/<sid>__tri2/
  (scene.usda 32b1bf47, base 64d4c26d, staged_isaac = settle-0 export with kit 08f12c7a).
- REQUEST (film agent): add 'egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d<TAB>FR_SETTLE=0<TAB>tri2 2026-11-15: RSS stick-on-free-rigid settle diverges
  once the bin floor no longer encloses adhesive_strip' to per_scene_overrides.tsv in the kit. Then I publish with kit v3 (base_fixes_staged_dir above)
  and write REQUEST RELEASE + tell you to NOTE l2a. Alternative: RSS owner fixes rss.stick on light free rigids, then a normal settle-100 publish.

## 2026-11-15T15:25Z d69e0064 kit v3 publish FAILED (kit3_21487b): DECISION needed
- Pool job ran on this VM: 2 h slot wait, then runner timeout (3 h) at 15:19Z. Before that the kit's own gates had already rejected it:
  fresh live-pipe export (kit filmtk_20b0ddf8), L1 on it 25/29 (seal_01/02/03 'open', pouch containments), accepted=False, regression = seals pass->fail.
  The pack goal (6daacf9b + 6 pouch npys) was built by isaac_pack for the shipped isaac_fr 6383da10 and does not transfer to a new export.
  Orphaned export from that job (PIDs 49084/49089, my job dir) killed by PID. A stale kit claim for d69e (kitpool 21487b) may remain.
- The staged fix itself is task-only: fixes_staged/egoinfinity__d69e0064...__tri2 = task.json (seal_05 -> L2) on the SHIPPED bundle 6383da10,
  L1 29/29 stable, VERIFY with goal_md5 + npy md5s (04:46 request done).
- Options: (a) release it as a task-only fix on 6383da10 without a kit re-export (recommended; nothing in the twin changes);
  (b) rebuild the pack goal on a fresh live export (pack tool b03982aa cfg4, ~1 h here) and publish with KIT_START, accepting a new bundle;
  (c) hold d69e. I'll do (b) only if you choose it.

## 2026-11-15T15:27Z WAITING: film kit FR_SETTLE=0 override for ef6fe8df (since 15:20Z); d69e0064 decision (since 15:25Z)

## 2026-11-15T15:23Z REQUEST RELEASE: egoinfinity__GX011212_d29fc8bb7779__tri2 (inbox 15:07 done)
- VERIFY.json level1.goal_npy_md5 = {"band_goal.npy": "77029414892823cb5f7f94387062e428"}, taken from the run's own record
  results/after/level1/goal_files_md5.json (kit run 2026-11-15T12:23:53Z, written by the l4j backfill). Matches the staged band_goal.npy and the goal md5 72cde4b7.
  Old VERIFY kept as VERIFY.json.prev_tri2_gnpy. Dir: gs://rss-frozen1000-sync/fixes_staged/egoinfinity__GX011212_d29fc8bb7779__tri2/

## 2026-11-15T15:23Z ef6fe8df: publish inputs ready, still waiting on the FR_SETTLE=0 override
- kit v4 publish_fix.sh c12678de KIT_CHECK_ONLY: CHECK_OK (base egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d__tri2, changed file: scene.py).
- Kit LATEST is still filmtk_08f12c7a; its per_scene_overrides.tsv has no ef6fe8df line (only 0ebed0ea). A plain settle-100 export diverges (15:20Z header).
  Once the override is in LATEST I'll run: KIT_POOL=1 bash publish_fix.sh egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d <twin_fix> <goal_used.json> egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d__tri2, then REQUEST RELEASE + tell you to NOTE l2a.

## 2026-11-15T15:26Z d69e0064 kit claim released; ef6fe8df parked
- Removed my stale kit claim film_reexport/claims_kit/egoinfinity__d69e00640c1d4d86b4efa53fa4e626a3 ('kit:20261115T121843Z rss-fix-l4', from kit3_21487b, which FAILED 15:25Z). There was no queued or running job for it. No rebuild, as instructed.
- ef6fe8df is parked until f7c answers on the rss.stick flip of the free strip. Staged dir __tri2 and publish inputs are ready (work/kit3/{tw,in}).

## 2026-11-15T15:26Z WAITING: ef6fe8df on f7c (stick/runtime), since 15:25Z. No other open items; no PIDs.

## 2026-11-15T17:30Z kit v6 self-check of pending stagings
- Unreleased __tri2 stagings: ef6fe8df (parked on f7c) and GX011212 (task-only, release requested 15:23Z; no kit re-run needed).
- ef6fe8df with kit v6 publish_fix.sh 709f94ff, KIT_CHECK_ONLY: CHECK_OK (base egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d__tri2, changed: scene.py). Ready for the KIT_POOL=1 publish once f7c's option A is deployed.
- Waiting for scratch/tri3/open_list.tsv (odd md5(sid) parity scenes).

## 2026-11-15T17:55Z open_list.tsv (tri3, 17:49Z, 6 scenes): my ODD md5(sid) share has nothing unowned
- ODD: eval_1__898c69ae and eval_3__GX011574 are live f7e. eval_4__raw_7543ceeac700 is the parked carton-crease scene (film/crease owner per my brief). Its staged dir egoinfinity__raw_7543ceeac700 (not ACCEPTED) has 6 rigid checks PASS; the 4 flap-tip containments read 0.0 because the goal carton is closed, and an L1 goal can only move a deformable rigidly. Classified, not touched. Two ways forward: an opened-carton goal shape from the crease owner, or the 4 flap-tip checks go to L2 unchanged (same as the film-fold precedent). I recommend L2 if the crease work isn't close.
- EVEN (tri3's), for info: 019fea70_t0156 is my staged task-only fix (fixes_staged/..._t0156__tri2, ACCEPTED, goal md5 in VERIFY since 12:19Z). It is listed as 'awaiting release': it is still pending and needs nothing from me. Please confirm it is in the release queue.
- No new fixes possible from this list. ef6fe8df: kit v6 CHECK_OK, still parked on f7c.

## 2026-11-15T17:55Z WAITING: ef6fe8df on the f7c option A deploy (since 15:25Z); new queue items (open list had none unowned for odd parity). No PIDs.

## 2026-11-15T17:59Z NOTE stack-collapse review (3 borderline scenes): all three = real settling, NO collapse, no fix
Method: scratch/tri2/stackcollapse/stk_pairs.py on film_reexport/out/<sid>/isaac/scene.usda (= to_gcp copies, same size/date order). For every pair scan.py flags:
xy-matched vertex gaps, vertical-order flips vs restShapePoints (a layer that passed through another flips), and min 3D vertex distance vs the
mesh contact thickness (2 x physxCollision:restOffset). Per-pair output: scratch/tri2/stackcollapse/<sid>_pairs.txt.
- 04e8f42b unsorted_tag_pile (f31c458e, selfCollision on): 124 flagged pairs, 0% order flips, min 3D gap 1.1 mm (median 1.2) >= contact thickness 1.0 mm
  (restOffset 0.5). Authored loose-pile pitch 2.5 mm compacts to ~1.1 mm per layer = tags resting on each other. VERDICT: settling. (L1 PASS on this bundle.)
- GX011116 stock_blanks (8145377c, selfCollision on): blanks stand/lean (per-blank z range 38-100 mm), so mean-z dz is not a stack pitch. 32 flagged pairs,
  min 3D gap 2.1 mm (median 8.8) vs contact thickness 0.5 mm; order flips only 1/6 and 1/32 matched verts on steep leaning sheets with >=2.1 mm clearance
  (xy-matching artefact, no contact). VERDICT: not collapsed (resting/leaning).
- 019ff122 t0000 loose_sheaf_back (db70dc28): the 1 flagged pair (c16-c23) has min 3D distance 23 mm and no xy-overlapping vertices: tilted sheets whose
  bounding boxes overlap. VERDICT: not collapsed (false positive).
Suggestion for scan.py: add min 3D component distance < 2*restOffset (or order flips) as a second condition; mean-z dz alone flags leaning/tilted sheets and compacted loose piles.

## 2026-11-15T18:24Z REQUEST: re-score released fixes with their STAGED goal (notvalid58: re-score used the wrong goal)
Finding (my notvalid58 rows): the L1 re-score service is an LLM agent that starts from from_gcp/.../doability/prior_goal.json and builds its
own goal. It does NOT load the released fix's fixes_staged/<dir>/goal_used.json. Released fixes therefore score NOT_SHOWN on goals that were
never the fix. Deterministic L1 (live toolkit level1 91b54a6f / doab_eval f4912395) on the RELEASED bundle with the STAGED goal:
- holoassist__R150-02Sep-Graphicscard: to_gcp scene.usda 48fdf2e4 = staged; re-score goal 5b4c51ad (prior c6d8060d) vs staged a0d7a390.
  Pool tri2_rel1_05a08d (rss-pool-s14): PASS 10/10, stable, no joint breaks. Evidence gs jobpool/out/tri2/tri2_rel1_05a08d/out.tgz
- eval_1__e77b8baf86e146188f6bf05daa75271f: to_gcp scene.usda fa278319 + doab/task_rss.json 4336a399 = staged (fixer2p); re-score goal
  2452e2b3 vs staged 0d9ce705. Local L1 runs/<sid>/rel1: PASS 21/21, stable.
- openaoe__raw_019fe12e..._seg_3__t0000: released 15:11Z = film out 715201c2, whose VERIFY (05:53Z) already has L1 10/10 with the staged goal
  ac8d919a. The only L1 in from_gcp (11-14 06:40Z, PASS) predates the release. Pool confirm tri2_rel1_f3c5d3 running.
- egoinfinity__c06c78162f9647ff816a06505271573a: to_gcp 07fbb805 = staged; re-score goal 37a184dc (rebuilt bag shapes) vs staged 43f99544 +
  results/pack/mailer_*_points.npy. Pool tri2_rel1_bd1ec9 running.
Ask: have the re-score service (or release agent) run level1.py with fixes_staged/<dir>/goal_used.json (+ its npys) for every released
fix and record that result in frozen1000_L1_STATUS. I'll add the remaining results as they finish. Other agents' released fixes in
notvalid58 are probably affected too.

## 2026-11-15T18:30Z REQUEST: 2 physics/exporter scene_defects from notvalid58 (handing over per 17:27 rule)
- egoinfinity__GX011112_7a6367ded0f4 (tape-sealed carton): the released bundle ed698c15 + staged goal (fixes_staged/<sid>/goal_used.json
  510e1e37, pool tri2_rel1_f73b9e) still breaks all 4 *_adhesion_* snap joints (level1 joint_breaks lists the 4 snapped_0 joints; the check
  reads correctly). Cause (prior L1 report, consistent with my run): (1) top: the top_tape_laminate stick puts the tape sheet 0.85 mm INSIDE
  the 4 mm top flap in any mated pose. The sheet sits on the flap side of the backing, which is a twin geometry/stick placement error. Peeled
  laminate -> top snaps hold. (2) bottom: the 1.2 mm bottom backing carries the upright carton, so the bottom snaps break even when mated
  (0.11 mm). Options: (a) twin fix: laminate on the outer side of the backing (tape geometry, f7c owns tape) + check whether the bottom
  backing should be load-bearing (source video; not verified by me) -> geometry fix if not; (b) L2.
  Recommend (a) via f7c (tape owner). I have not touched it.
- egoinfinity__84d6a129f48e4aea8a256564a738e8db (phone case snap): exporter gap. The rigid inner_shell_1 attached to the soft outer_case_1
  (case_snap) blows up in the snapped state even with PhysicsFilteredPairsAPI (fixer4f/1am evidence; last L1 11-15 00:50 inner_shell_1
  thrown, 2 containments 0.0). film claims_live (l4j 06:58Z today) is on it, so I am leaving it to film/f7c.

## 2026-11-15T18:34Z NOTE: scope of the staged-goal problem (all 58 rows) + c06c7816 PASS
- c06c78162f96 (eight wallets/mailers): pool tri2_rel1_bd1ec9 on released 07fbb805 with staged goal 43f99544 + pack npys: PASS, stable.
  Confirmed so far: R150, e77b8baf, c06c7816 = VALID with their staged goal on the released bundle (019fe12e pool run still queued).
- Scan of all 58 notvalid58 rows (gs scratch/tri2/notvalid58_goalscan.tsv; cols: id, class, assign, last L1 time, release time,
  last L1 goal md5, ACCEPTED fixes_staged dirs with goal_used md5): 37 rows have an ACCEPTED staging whose goal_used.json is NOT the goal
  of their last L1. Only 019fea70 matches. Some stagings are newer than the last release (not released yet), but for released ones the
  L1 status is scored on the wrong goal.
- Recommendation: one deterministic re-score pass, level1.py with fixes_staged/<dir>/goal_used.json (+ npys) on the released to_gcp bundle,
  for every row whose released scene.usda md5 = staged md5. That is the most-scenes-per-fix item on the list. I can post it as pool jobs (prio 5,
  one per scene, read-only, Result: self) for all 37 if you approve (it covers rows assigned to tri3/keep:*). Meanwhile I do my own rows.

## 2026-11-15T18:39Z REQUEST: egoinfinity__fcf71dbdd2ef (3 boxes in 3 flat bags): film-on-thin-lid penetration (physics), not goal/check
- Rebuilt the goal with isaac_pack b03982aa on the released bundle 476967a4 (bag poses fitted to the prior goal, flat bags, film draped):
  pack1 (default) gate fails on 1 bag; longer drape 3 s fails on all 3; clear 4 mm fails on 2; boxes centred in the bags (grid 1x1) fails
  on 2; centred + clear 4 mm fails on 2. Full L1 on the pack3 goal: 10/13, stable, the 3 box-in-bag containments 0.0 (3-7 film pts inside).
- Probe (scripts/probe_filmin.py, logs the points the evaluator counts): 45/49 counted points are INSIDE the 2 mm lid plate near its hinge
  edge (box frame x 0.017-0.0195 of 0.021, z 0.0155-0.0165; lid plate 0.0155-0.0175), i.e. 1-2 mm below the lid top: the draped film sinks
  through the lid's top face. 4 more sit 0.05-0.5 mm inside the hinge wall's inner face. The check is right (the film is inside the box).
- Why: the bag is snug. Interior 89 x 80 mm; box 45 x 42 x 20 mm; the top layer needs ~93 mm to go over the box with seams at mid-height,
  so the film is under tension and PhysX pushes surface-deformable particles 1-2 mm into the thin (2 mm) rigid lid at the edge. Real bag:
  fits, film cannot enter the lid.
- Options: (a) physics/exporter (f7c/film): film vs thin-rigid contact under tension (thicker lid collider / contact offset / solver iters);
  (b) Level 2 for the 3 box-in-bag containments; (c) leave. Recommend (a), then I re-run the pack goal (tooling ready, ~8 min).
  Evidence: gs scratch/tri2/egoinfinity__fcf71dbdd2ef4d87811873388324f9e9/{evidence_packs.tgz, probe4_PROBE.txt, probe_filmin.py, bagfit.py}.

## 2026-11-15T18:40Z NOTE: rescore_staged.tsv posted + handover of v2-reassigned scenes I touched
- gs scratch/tri2/rescore_staged.tsv: R150 PASS 10/10, e77b8baf PASS 21/21, c06c7816 PASS 16/16 (all stable, released bundle + staged goal,
  level1 91b54a6f / doab_eval f4912395). 019fe12e seg_3 pool job still running; I add its line when it lands.
- Now assigned elsewhere in v2. Nothing staged by me for these, findings only:
  fcf71dbd (tri4): REQUEST above (film sinks into the thin lid under bag tension; check correct; pack tooling + evidence on gs scratch/tri2/<sid>/).
  GX011112 (tri4): REQUEST above (tape snaps really break: laminate inside the flap + load-bearing bottom backing).
  84d6a129 (tri5): exporter soft-attachment gap, film live claim. R150/019fe12e/c06c7816 (tri3) and e77b8baf (tri6): VALID with the staged goal,
  only the re-score is needed (the ops agent re-queues them).
- Going to my v2 rows now: 019fea70 t0156 (my own staged fix) first.

## 2026-11-15T18:47Z NOTE: my notvalid58_v2 rows (10): classification
- Skipped (live claim/owner): 7ef6ee90 (tri1 triage claim 13:29Z), b9f27076 + 6dd5c6df (fg1 stagings today), GX011128 (volbind f7d + tri1
  staging), c03acad4 (tri3 claim + staging). Classified only: GX011574 (MPM tray exporter, parked for fixer7/f7e), Video_8e0ce819 (deferred
  after-release, user 11-13), raw_81aae (task requires the pouch upright, height > 0.82 and upright >= 0.75, so it needs a standing-bag
  drape that isaac_pack lacks; DECISION from 11-14 stands).
- 0ead91b2: released bundle ff4811ec + task.json = fixer1ap staging, but the last L1 used goal d3060b07, not the staged 67e754af. Pool L1 with
  staged goal (tri2_rel1_061df8) running -> rescore_staged.tsv.
- 019fea70 t0156 (my task-only fix, held clause -> L2): ACCEPTED staging __tri2 since 11-14 20:44, but NOT released (to_gcp task.json still
  bd1ad158, staged 27c253ac). Live-toolkit L1 refresh running (tri2_rel2_a926dc); REQUEST RELEASE follows with the result.

## 2026-11-15T18:58Z REQUEST RELEASE: openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156__tri2
- fixes_staged/openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156__tri2 (ACCEPTED 11-14 20:44Z; task.json only: held 'membrane raised' height check moved unchanged to level2_checks_tri2).
  Not released yet: to_gcp twin/task.json is still bd1ad158 (staged 27c253ac); bundle scene.usda 7716f3f7 = VERIFY.
- Fresh L1 on the live toolkit (level1 91b54a6f / doab_eval f4912395), pool tri2_rel2_a926dc (rss-pool-s2): PASS 1/1, stable, goal c141d3af =
  staged goal_used.json. Results added under results/rel2_live/. GX011112: noted, dropped; I had not started on it.

## 2026-11-15T19:16Z RESULT: rescore_staged.tsv complete (5/5 VALID with the staged goal on the released bundle)
gs scratch/tri2/rescore_staged.tsv (level1 91b54a6f / doab_eval f4912395, all stable, no joint breaks):
R150 10/10 (tri3 row), e77b8baf 21/21 (tri6), c06c7816 16/16 (tri3), 019fe12e seg_3 10/10 (tri3), 0ead91b2 23/23 (mine).
Tell tri3/tri6 to skip those 4. Only the L1 status needs updating (ops re-queue). 019fea70 t0156: REQUEST RELEASE above (fresh PASS 1/1).

## 2026-11-15T19:17Z REQUEST: film src upload for 019fea70 t0156 (kit v7 refuses: no film src)
- inbox 19:05: KIT_CHECK_ONLY KIT_POOL=1 publish_fix.sh (58feefcb) openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156 <twin_fix> <staged goal c141d3af> openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156__tri2 ->
  "REFUSED: no film src gs://.../film_reexport/src/openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156/ (shipped baseline); ask film/coordinator for the NAS upload".
- Options: (a) upload the NAS scene to film_reexport/src/<sid>/ (+UPLOADED), then I publish via kit v7 KIT_POOL=1 at once (inputs ready:
  work/kit3/tw/<sid>, goal work/kit3/in/<sid>__tri2/goal/); (b) release it as task-only on the unchanged bundle 7716f3f7 (00:34Z rule:
  task-only fixes on an unchanged bundle stay as they are; the fix is task.json only, scene.py unchanged; fresh L1 PASS 1/1 in
  results/rel2_live). Recommend (b); (a) if the release agent needs an out/ bundle anyway.

## 2026-11-15T19:17Z WAITING: 019fea70 t0156 (src upload or task-only release, since 19:2xZ), ef6fe8df (f7c option A deploy, since 15:26Z), re-score results of my v2 rows (ops queue)
Progress (session 29): done = rescore_staged.tsv 5/5 VALID (R150, e77b8baf, c06c7816, 019fe12e, 0ead91b2); 019fea70 fresh PASS + release request;
REQUESTs for GX011112 (tri4 now), 84d6a129 (film), fcf71dbd (f7c2; pack tooling ready). Blocked: raw_81aae (standing-bag drape), GX011574 (MPM),
Video_8e0ce819 (after-release). Other v2 rows are under live claims (tri1/tri3/fg1/f7d). No processes of mine running.

## 2026-11-15T19:38Z WAITING: ef6fe8df (f7c option A deploy, since 15:26Z); re-score results of my v2 rows (ops queue, since 18:59Z)
019fea70 t0156 released (19:37Z) -> closed. No other open items; no PIDs running.

## 2026-11-15T22:17Z NOTE A1c census: 5 scenes affected (light <10 g body + soft k<500), 1 unprobed
gs://rss-frozen1000-sync/scratch/tri2/a1c_census.tsv (all fed pins on bodies <10 g; k_node = per-pin k, K = k x alive pins).
Method: spec scan of all 900 to_gcp twins (stick, or join/snap/plug with a particle side), then an RSS build + 1 step on 101 candidates (f7c list of 27 + scan)
to read the real fed pins (mech.pins, feedback, body mass). 89 built ok; 11 have no mechanisms (0 fed pins); 1 unprobed.
LIGHT+SOFT: ef6fe8df adhesive_strip 2 g: liner_adhesion k=50 x45 (K 2250), flap_carrier_bond k=1 x30; backing_card 4 g card_lamination k=0.1 x117 |
4e47fa94 backing_card_tab 5 g card_tab_bond k=1 x48 | 705bcec1 backing_card_2 6 g card_lamination_2 k=0.1 x136 |
7680a640 plastic_strip_1/2 3 g tag_strip_snap k=74 x27 (K 2000) | raw_a8fdc5ab flex_terminal 0.5 g flex_terminal_bond k=400 x5.
Light but stiff (k>=1250): GX011112, GX011212, GX011526 (0 alive), raw_a5aacca7, 019fd5b1 t0171, 019fd698 (0 alive), 019fdb94.
Unprobed: 019fe12e seg_3 (RSS build >1200 s): 2 snaps (state separate) cloth holder/strap -> 2.4 g clip base, k unknown; treat as candidate.
Not counted: d2d03f0f tag-cord joins to 0.1 g locks are MuJoCo-native (rod backend, 0 fed pins); 84d6a129 case_snap k=19 x779 but body 22 g.

## 2026-11-15T22:17Z WAITING: ef6fe8df (f7c option A deploy, since 15:26Z)
A1c census delivered. No other open items; no PIDs running.

## 2026-11-15T22:18Z NOTE after-release list (inbox 22:14Z): GX011587 staging withdrawn, nothing else of mine
- GX011587 (punch press): my staging egoinfinity__GX011587_6676c1ea21bf__tri2 (04:02Z, task.json only) has been withdrawn. ACCEPTED was moved to ACCEPTED.withdrawn
  and STATUS.md now says 'do not release'. Content is left as is. I can't tell from here whether the 04:22Z batch-1 release already took it; please check the release ledger.
  Finding for later: the five checks mechanism_state(washer_i)=="stamped_and_ejected" can't be measured in Isaac (no mechanism 'washer_i' in the manifest).
  They are history clauses (press stroke + air ejection happened), so they go to L2 unchanged. The 5 containment checks PASS 5/5 at L1, stable
  (level1 a4b32b18 / doab_eval 6cb7a08e).
- ea83fcee, 45889e3c, Video_8e0ce819: classified only, never staged by me (already noted 05:36Z / 19:17Z). GX011139, GX011151: not mine, not touched.
  Their staging dirs belong to others (GX011139/GX011151 without suffix, Video_8e0ce819__tri6).
Still WAITING: ef6fe8df (f7c option A deploy, since 15:26Z). No PIDs running.

## 2026-11-15T22:27:59Z NOTE work-stealing scan (inbox 22:26Z): no unstarted notvalid58_v2 row left
- Scanned all 58 rows vs claims/ (46 files), fixes_staged/, rescore_queued.tsv (work/nv58/). Every non-keep row is claimed, staged by another agent, or in the ops re-score queue.
- Unclaimed but not free: 00be8c5b, 45867f5c, fcf71dbd, GX011112 (tri4/tri5 staged); 39fc7ea2, 6dd5c6df (fg1 staged); 84d6a129 (film); GX011574 (f7e, MPM exporter parked); 019fea70 t0156 (released).
- No re-score results file on gs yet; if one comes back failing with the released goal and has no owner, I can take it.

## 2026-11-15T22:27:59Z WAITING: ef6fe8df (f7c light/soft A1c fix, since 15:26Z); free for new rows or failed re-scores

## 2026-11-16T00:03Z ef6fe8df: flap_carrier_bond preload fixed in the twin, restaged; publish waits on the f7c engine deploy
- Confirmed f7c2's finding: the bag lip (top layer past the mouth) was built flat 4.8 mm above the strip top. The stick anchors nodes beyond
  one contact radius at 2 mm, so 30 lip nodes started stretched (up to 5.7 mm). Reference frames show an ordinary self-seal bag, no
  pre-tensioned flap, so the preload is not real.
- Twin fix (twin_fix3, on top of the bag_bin +40 mm fix): lip_angle 0 -> -0.14989 rad (the thin lip droops and its last row rests exactly one
  contact radius on the strip); strip + liner x +3.5 mm (that row lands on bare carrier beside the liner; liner/strip layout unchanged);
  flap_carrier_bond reach .006 -> .001 (bond only what touches, same as liner_adhesion). Masses, holds, break forces, task.json and goal unchanged.
  At build: 13 bonded nodes, all at 2.0 mm (stretch 0, was up to 5.7 mm); lip 5.7 mm clear of the liner.
- Settle (100 RSS steps) on f7c's 16:20 A1c prototype (the only one on gs): strip still, q identity. Live solver here still flips the
  strip (same pre-existing behaviour with either stick alone). I can't run f7c2's corrected engine here (not on gs).
- Restaged fixes_staged/egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d__tri2: staged_twin/scene.py 299f5b48, unified DIFF.patch,
  FIX.md, STATUS.md. Old settle-0 evidence moved to superseded_fix1s0/. No VERIFY.json until the kit publish, so nothing in the dir is
  releasable yet. Kit v7 (58feefcb) KIT_CHECK_ONLY: CHECK_OK. Twin + logs: gs scratch/tri2/egoinfinity__ef6fe8df.../twin_fix3/.
- REQUEST (via coordinator to f7c2): optional quick settle of scratch/tri2/<sid>/twin_fix3/twin on the corrected engine. When the engine fix is
  deployed, tell me and I'll run the kit v7 KIT_POOL=1 publish, REQUEST RELEASE, then you NOTE l2a.

## 2026-11-16T00:03Z WAITING: ef6fe8df kit publish waits on the f7c light/soft fed-pin engine deploy (since 2026-11-16T00:03Z)

## 2026-11-16T02:30Z ef6fe8df: kit v7 publish posted on GATE A engine
- Local engine = ledger GATE A (feedback a78df376, mirror 1628c638, bridge 5d81461d). RSS settle probe 100 steps: twin_fix3 strip stays put
  (q identity, z 0.7666, no flip), bag/liner steady (runs/<sid>/probe_gateA_twin_fix3.txt); released twin also steady.
- twin_fix3 = flap laid within one contact radius of the strip (lip_angle -0.14989), strip+liner x +3.5 mm, flap_carrier_bond reach 6->1 mm
  (13 bonds at rest, zero preload), bag_bin +40 mm (floor no longer under strip/liner/flap). Source clip: ordinary self-seal bag, no pre-tensioned flap.
- KIT_POOL=1 v7 (58feefcb, LATEST 6355aa7e) base egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d__tri2, goal b791165b: job jobpool/queue/4_film_kitpool_a0c04050be327ac10634ea4d_20261116T022925Z.md.
  REQUEST RELEASE follows when RESULT.md passes.

## 2026-11-16T03:21Z REQUEST RELEASE: egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d__tri2 (ef6fe8df)
- fixes_staged/egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d__tri2 (VERIFY written by kit v7: verdict PASS, base = this dir). out/: film_reexport/out/egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d/ scene.usda d92eff18.
- Changes (scene.py only, 299f5b48): flap laid within one contact radius of the strip, so the carrier bonds start with no preload; flap_carrier_bond reach 6->1 mm;
  strip+liner x +3.5 mm; bag_bin +40 mm (strip/liner/flap no longer inside the bin floor, inbox 14:43). Task and goal unchanged in intent.
- Evidence: kit pool L1 (run 03:19Z, GATE A engine) 9/9 pass, stable; goal_md5 b791165b. Local RSS settle: strip steady 100 steps.
- Please NOTE l2a: the liner edge is now reachable (strip/liner rest on the bag, not inside the bin floor).

## 2026-11-16T03:41Z ef6fe8df republish on kit filmtk_9eb32583
Republished KIT_POOL=1 (publish_fix v7 58feefcb; pool job reads kit LATEST = filmtk_9eb32583 at run time). Job: gs://rss-frozen1000-sync/jobpool/queue/4_film_kitpool_a0c04050be327ac10634ea4d_20261116T034108Z.md.
Will verify the VERIFY pairing (exporter 1b3999cc / film pipe a49e46a7) and L1, then REQUEST RELEASE again. The old d92eff18 publish is superseded.

## 2026-11-16T04:24Z REQUEST RELEASE: egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d (republished on kit 9eb32583)
fixes_staged dir: gs://rss-frozen1000-sync/fixes_staged/egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d__tri2/ (VERIFY.json written by kit v7; previous VERIFY kept as VERIFY.json.prev_kit_20261116T034108Z).
Bundle: gs://rss-frozen1000-sync/film_reexport/out/egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d/ scene.usda a1e283196d5b784ca5694b0c12ead4ed (replaces d92eff18). Kit filmtk_9eb32583 on rss-pool-s6, job kitpool_a0c04050be327ac10634ea4d_20261116T034108Z.
Pairing: shared_usd_export 1b3999cc / patched film pipe a49e46a7. Twin scene.py 299f5b48 (flap lip droop + strip/liner x +3.5 mm + flap_carrier_bond reach 1 mm, bin +40 mm), unchanged since the 02:29 publish.
L1 (release run 2026-11-16T04:22:37Z): 9/9 checks, stable, goal b791165b. Please NOTE l2a (strip/liner/flap now rest on the bin floor).

## 2026-11-16T04:53Z NOTE 019fea70 seg_2 t0156 held_raised: person LIFTS the membrane, so the L2 primitive is wrong, not the spec
- Source clip (twin/ref frames): phase 27.4-29.04 s is "connector end and membrane raised again above the base; clip ends during this lift".
  Frame t029.00 (last): both hands hold the whole clear membrane in the air above the open base. The left (connector) end is roughly 10 cm or more up,
  the right part sags but is off the base floor, and no part rests on the base. Frame t027.00 is the earlier align phase (flat on the base, pressed).
- So 'held_raised' (height(membrane centroid, keyboard_base) >= 0.025 m, hold 0.2 s, moved to L2 unchanged) matches the clip. In the video the
  membrane is lifted, not slid along the surface. No spec change, so no DECISION. Please tell l2op: their Level 2 primitive has to lift the sheet
  (grasp the connector end plus the far edge, raise it >= 25 mm centroid and hold) instead of a surface slide.
- Evidence: ~/rss/agents/tri2/runs/openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156/twin/ref/t029.00.jpg (local), task phases in twin/task.json.

## 2026-11-16T18:02Z NOTE: diagnosis of the 17:52Z assignment (535f7809, 019ff0a1 t0193 / t0257 / t0065)
- eval_1__535f7809 (dustpan tissues): this is not a check defect in the grader. The 11-15 19:57Z re-score (gs from_gcp/l1direct/<sid>/l1g_523) loaded the staged goal
  (06c0a988) but the BASE doab/task_rss.json (to_gcp md5 eb7833d2). That task points the 4 Inside checks at the render mesh .../base_link/softbody_mesh, which
  is graded as a rigid origin that never moves with the deformable, so tissue_0/1 get 0.0. The ACCEPTED fix fixes_staged/535f7809e01f43448f6ff90ecf687f8a (fixer4g:
  args.a -> deformable body base_link, task_rss 21c9594b, scene.usda c4064beb unchanged, no threshold change) is not in to_gcp. Fresh local L1 on base +
  staged doab/ with live level1 97b6dd0f / doab_eval f4912395: PASS 9/9 stable (tissues 1.0/0.993/0.966/0.991). tri1 also got 2x PASS (13:37Z, 91b54a6f).
  => it needs a RELEASE of that staged dir (task-only), or a re-score that uses the staged task_rss.json. Request below.
- 019ff0a1 t0193: the 11-15 19:44Z re-score (l1g_513) used exactly the released inputs (scene.usda 0a73dea3, twin task 0a0b8e31, goal 8569bbe7 + npy f77f7cf0).
  Its only failure is containment purple_card in clear_bag 0.914 < 0.95, stable. The grader change 3bd43550 -> f4912395 only adds b_set, so this is run variance.
  The film AABB top was 0.7857 in the failing run vs 0.7887-0.7901 in passing runs. Same inputs, live toolkit, local: rv1 PASS 9/9, rv2 PASS 9/9 (card 1.0); tri3 05:12Z
  PASS 9/9. That makes 3 PASS / 1 FAIL. Two more repeats (rv3, rv4) are running to measure how often it fails; I'll report whether it's a marginal goal (re-pack with more
  card margin) or a re-score outlier.
- t0257 and t0065: neither is in notvalid58/_v2. Their last L1 (11-14) PASSED 5/5, and the film out VERIFY (re-export 11-16) is PASS with l1 5/5 shipped and re-export.
  Nothing to fix unless your status CSV shows a newer failing run; if so, please send me its path.

## 2026-11-16T18:02Z REQUEST RELEASE: eval_1__535f7809e01f43448f6ff90ecf687f8a
- Dir: gs://rss-frozen1000-sync/fixes_staged/535f7809e01f43448f6ff90ecf687f8a/ (fixer4g, ACCEPTED 11-13; tri1 coverage audit + live re-verify 11-15). Task-only:
  doab/task_rss.json eb7833d2 -> 21c9594b (+ doab_info.json). The 4 Inside(tissue_N, dustpan_1) checks get args.a = the deformable body base_link instead of the
  render mesh softbody_mesh. Thresholds unchanged; scene.usda c4064beb unchanged; goal_used.json 06c0a988 (the same goal the re-score loaded).
- New evidence (live level1 97b6dd0f, doab_eval f4912395): PASS 9/9 stable, gs scratch/tri2/eval_1__535f7809e01f43448f6ff90ecf687f8a/fix1_1759/ (level1_result + input md5s).
- The 11-15 re-score failed only because it used the unreleased base task_rss.json. When re-scoring after release, use the staged task_rss.json.

## 2026-11-16T18:14Z REQUEST RELEASE: openaoe__raw_019ff0a1-d518-4f14-9aea-ec79f79e41c9_seg_1__t0193 (goal-only)
- Dir: gs://rss-frozen1000-sync/fixes_staged/openaoe__raw_019ff0a1-d518-4f14-9aea-ec79f79e41c9_seg_1__t0193__tri2/. Bundle unchanged (0a73dea3) and twin unchanged
  (task.json 0a0b8e31 = released). DIFF.patch is empty on purpose. No kit publish is needed (goal-only on an unchanged bundle, 00:34Z rule).
- Why: the released goal 8569bbe7 was marginal, not a one-off re-score failure. On the same inputs and toolkit, purple_card-in-clear_bag failed in 2 of 6 runs
  (re-score 0.914, local rv3 0.857, threshold 0.95). The card's -x edge sat 1-2 mm inside the film box, and that box edge is set by one corner seam particle of the
  coarse 6x4 sleeve, which drifts 2-3 mm.
- Change: purple_card x +3 mm inside the packed sleeve (now centred between the seams: 75 mm card in a 95 mm sleeve). Film points npy (f77f7cf0), bag, butterflies, tassels
  and all checks/thresholds are unchanged. New goal_used.json md5 1a8a4bd0 (VERIFY level1.goal_md5 / goal_npy_md5 set).
- L1 (live level1 97b6dd0f, doab_eval f4912395): 6/6 PASS 9/9 stable (c3a..c3f), card 1.0 in every run, film goal drift median 0.5 mm, start stable 0/9 holding.
  A +4 mm variant also passed 2/2. Re-pack attempt: my packer copy b03982aa blew the sleeve open even with an unshifted input (fixer1ab's cd9a565b isn't on gs), so I dropped it.
- When it is re-scored, please use this staged goal (both files).

## 2026-11-16T18:14Z WAITING: release of 535f7809 (fixes_staged/535f7809...) and 019ff0a1 t0193 (__tri2), requested just now; no other open items, no PIDs.

## 2026-11-16T18:55Z NOTE 2243fac5 (egoinfinity__2243fac5e9504ab19699adf036ee6e56): what holds it
- No pending fix and no live claim: 'fixer1c queue (claimed)' is stale (fixer1c gone; no claim files on gs, not in frozen1000_fix_queue.csv).
  The only staging is fixer1p's fixes_staged/egoinfinity__2243fac5...(ACCEPTED 2026-11-13 23:02): goal-only, packed goal goal_used.json 6e0a0df7
  + bag_{1,2,3}_points.npy on the film bundle film_reexport/out/<sid>/isaac (scene.usda 65358d92, ACCEPTED 11-13 23:48).
- It looks ALREADY RELEASED: tri3's NAS listing (scratch/tri3/usable_ls.txt + FROZEN1000_PATHS.csv, 11-15 17:46Z) has it in Usable_Scenes_1278
  (exists=True, in_usable_folder=True), and MANIFEST.csv marks it usable with source fixes_staged + film_reexport/out. So 'not in Usable' in the status
  file looks stale. Please check on the NAS: Usable_Scenes_1278/egoinfinity__2243.../ scene.usda md5 = 65358d92? goal md5 = 6e0a0df7 or 8df5525c?
- Problems with the staging if the release gate looks at it again (pre-kit, 11-13 format):
  (1) VERIFY says 'scene unchanged', but staged_twin/scene.py (sha256 c5ce453f, fixer1b custom twin) != released to_gcp twin scene.py (5f29372e):
      bag cells (20,14) -> (10,7) (PE film, 2 mm particle radius, 10 mm quads; fixer1p twin REPORT.md). to_gcp still has the old bundle cc2f64f3.
      This is a real twin change (resolution only; material/mechanisms unchanged), and the film bundle and goal npys depend on it.
  (2) DIFF.patch is a/twin -> b/twin, task.json only (old format); its task.json edits are annotation 'note's only (all 51 checks identical to released).
  (3) VERIFY has no level1 goal_npy_md5 and an old toolkit (level1 ab0530a5).
- L1 robustness: the 'L1 VALID' in the status comes from the 11-13 LLM goal (from_gcp doability_level1 goal.json 8df5525c, bags rigidly posed flat).
  On the same bundle+goal, tri1's b_set comparison (scratch/tri1/gate_bset, same code path) gave 51/51 once and 50/51 once: clip_batch_3_7 sits 2 mm
  from bag_3's film edge with film on one side only -> not pocketed (0.0). So that goal is marginal. The staged packed goal 6e0a0df7 is the better one.
- Running now: 3 pool repeats of the staged goal 6e0a0df7 on 65358d92 + staged twin, live toolkit (tri2_sg{1,2,3}_f7c275). If 3/3 pass and the NAS copy
  differs from 65358d92/6e0a0df7, I'll republish via kit v8 (twin = staged_twin, goal 6e0a0df7, base = my own __tri2 staging) so the VERIFY/DIFF are
  correct, then REQUEST RELEASE. If the NAS already has 65358d92 + 6e0a0df7, only the status row needs a re-score with that goal.

## 2026-11-16T18:58Z NOTE 2243fac5: staged goal is solid on the live toolkit (3/3 PASS)
- Pool repeats tri2_sg{1,2,3}_f7c275 (level1 97b6dd0f / doab_eval f4912395) of fixer1p's staged goal goal_used.json 6e0a0df7 + bag_{1,2,3}_points.npy
  (d36afb1e/46193c2a/243d152b) on film bundle 65358d92 + staged twin: 51/51, stable, no name-map issues, worst move 3.6 mm, all three.
  Evidence: gs scratch/tri2/egoinfinity__2243fac5e9504ab19699adf036ee6e56/sg_1857/.
- So nothing is missing for L1. What to do depends on the NAS copy (I can't see it):
  (a) NAS Usable has scene.usda 65358d92 + goal 6e0a0df7 (tri3's 11-15 MANIFEST says it came from this staging + film out): it is released;
      just re-score the status row with goal 6e0a0df7 (not the LLM goal 8df5525c, which failed 1/2 in tri1's b_set run).  <- my reading
  (b) NAS has something else: release fixer1p's dir as is (goal + film bundle; ACCEPTED). If the release gate needs the twin (bag cells 10x7) in
      the current VERIFY/DIFF format, I can republish via kit v8 into a __tri2 staging, but that makes a NEW bundle md5 (needs fresh L1). Tell me if you want that.

## 2026-11-16T19:31Z 2243fac5 closed, idle
Inbox 19:31 noted: 2243fac5 = case (a), nothing more from me. Queue empty, no own PIDs running. DONE written.

## 2026-11-16T22:36Z REQUEST: f7c2 detail for 6dd48be2 (pouch_07/pouch_11 'crossed')
Please relay f7c2's OUT 2026-11-16T17:00Z (l4j) section on egoinfinity__raw_6dd48be2ef98: which particles/rows are crossed and how it was measured.
My own check of to_gcp twin/assets/settled_pouches.npz (scripts/pouch_cross.py, pouch_stack.py): index-paired top/bottom columns are NOT crossed in
any of the 13 bags (min dz 0.5-1.4 mm), and the upper-tier stock pouches (04-11) all drape similarly onto the tier below, so nothing singles out 07/11.
I need the criterion to regenerate faithfully. Meanwhile working 019ff4e1 t0120.

## 2026-11-16T23:16Z NOTE: 019ff4e1 seg_3 t0120 divergence diagnosed: engine-side (VBD<->MuJoCo proxy wrench on light rigid bodies), plus 2 twin defects fixed
- Reproduced locally (live RSS, bridge 04dc2e6c): the shipped twin dies in the build settle ('Linear velocity must be finite').
- Twin defects found and fixed (twin_fix2): (1) green_wall_plug_0/1 were authored 2.5 mm inside the packing_collar band (r 2.6 mm at z .7526, collar top .7525).
  Now they lie on the band (z .7556, y -.058, i.e. 2 mm toward the collar, still beside the packet mouth). (2) packing_collar.obj is inside-out (volume -21.6 cm3): face winding reversed.
  NEITHER fixes the divergence, so f7c2's 'authored contact' reading is only part of it.
- Root cause by elimination (a variant runs each):
  no wrapper = stable; wrapper moved 6 cm off the collar = stable 200 steps;
  wrapper raised 1 cm / collar kd 60 or default / order swap = diverges; collar static = the 0.8 g plug next to the wrapper gets flung.
  Traced body_f on the collar (9 g, weight 0.088 N) going into the MuJoCo step: -122 N, then -470 N, then -1.7e5 N within 6 substeps of the wrapper settle,
  while the 1 g film is at least 3.5 mm away at the start (no overlap). The superdex hand-back for the collar is zero, so the wrench comes from the VBD proxy coupler
  (newton SolverCoupledProxy, two_way, mass_scale 1). A 1 g film landing cannot push with 100+ N. This is the A1c pattern again (light body, soft contact), but on the VBD proxy path.
- No faithful twin change fixes it: moving the wrapper off the collar would change the scene, and the masses are real (cardboard collar ~8-9 g by area).
- REQUEST: route to f7c2 (VBD proxy wrench for light bodies). Evidence + scripts: gs://rss-frozen1000-sync/scratch/tri2/openaoe__raw_019ff4e1-f694-41ed-9798-e37370e9c935_seg_3__t0120/{ev/README.md,twin_fix2/}.
  Once an engine fix is live I'll re-test twin_fix2, then stage it (fixes_staged_check) and publish via the kit. 6dd48be2 is waiting on the f7c2 detail (22:36Z REQUEST).

## 2026-11-16T23:17Z WAITING: 6dd48be2 on the f7c2 'crossed layers' detail (since 22:36Z); 019ff4e1 t0120 on the VBD proxy engine fix (since 23:16Z). No jobs running.

## 2026-11-16T23:43Z NOTE 6dd48be2 settled_pouches.npz regenerated, kit publish posted
- Confirmed f7c2's finding with a nearest-neighbour layer-order check (scripts/pouch_stack.py): upper-tier stock pouches' bottom layers sit under the
  lower pouches' top layers (04-07 over 00-03: ~86 pts, up to 8.4 mm; 08-11 over 04-07: ~36 pts, up to 1.9 mm). (My 22:36Z index-paired check missed it.)
- Fix: stock_pouch_00..11 cache regenerated from the twin's own settle under the live engine (cache removed -> generic drape -> 1500 steps -> captured
  like run/capture_settled.py). 'pouch' (manipulated) entry unchanged. Result: 0 order violations, 0 crossings; rebuilt + 1000 steps stable.
  Only assets/settled_pouches.npz changes (c2f510c5 -> b4e35f78).
- Staged: gs://rss-frozen1000-sync/fixes_staged/egoinfinity__raw_6dd48be2ef98__tri2/ (goal = last L1 goal 2862f8af). Kit v10 KIT_POOL=1 posted
  (job 4_film_kitpool_finity__raw_6dd48be2ef98_20261116T234226Z): it runs L1 on both shipped and new bundle. REQUEST RELEASE follows on PASS.
  Evidence: gs://rss-frozen1000-sync/scratch/tri2/egoinfinity__raw_6dd48be2ef98/.

## 2026-11-17T00:48Z 6dd48be2 kit publish FAILED (nothing published)
- Kit job kitpool_finity__raw_6dd48be2ef98_20261116T234226Z (l4e): export ok, gates ok, but L1 with goal 2862f8af fails on BOTH bundles: shipped (film src) 2/5, re-export 3/5.
  Both fail pouch_seal closed (rot err 13 / 53 deg) and device-in-pouch containment (0.0); the re-export fixes label_adhesive (unmeasurable -> pass).
- So the old goal does not pass on the live toolkit even without my change. Running pool L1 on the released to_gcp bundle 4014075d and the new bundle 2252f663 to separate a stale goal from a real regression. Not REQUESTing release yet.

## 2026-11-17T01:02Z DECISION: 6dd48be2 (settled_pouches.npz fix) cannot pass the kit; the old goal fails on every new export
- Pool L1, live toolkit (level1 97b6dd0f / doab_eval f4912395), goal 2862f8af:
  released to_gcp bundle 4014075d (11-13) = PASS 5/5 stable; my re-export 2252f663 (npz fix, kit eb9190e3) = 3/5.
- Control: the film agent's LIVE re-export of the UNCHANGED twin (film_reexport/out, 11-16 11:02, ACCEPTED) is also 3/5 with the SAME two failures:
  pouch_seal closed (rot err 150 deg, mine 159 deg) and device-in-pouch containment 0.0. The kitpool run 20261116T193942Z (not mine) failed the same way.
  => The fails come from the current exporter's bag bundle versus a goal built on the 11-13 bundle. My npz fix is neutral: same 3/5, label_adhesive fixed, 0 crossed layers.
- Options: (a) rebuild the packed goal (pouch + device + seal mated) on the current exporter's bundle, then republish via the kit. That is a goal tweak with the same intent, but it applies to every 6dd48be2 re-export, so the film agent's out/ needs it too. I can do it with the pack tool, ~2 h.
  (b) the film agent or f7c2 first works out why the new exporter's pouch no longer closes and holds the device. (c) Keep the shipped bundle (valid) and park the npz fix until (a) or (b).
- Recommendation: (b) first. The same failure on the unchanged twin suggests an exporter/bag regression, which a goal rebuild would hide. (c) meanwhile. Staging fixes_staged/egoinfinity__raw_6dd48be2ef98__tri2 stays as is, with no REQUEST RELEASE.
  Evidence: gs://rss-frozen1000-sync/scratch/tri2/egoinfinity__raw_6dd48be2ef98/kit1_diag/.

## 2026-11-17T01:02Z WAITING: 6dd48be2 decision (since 2026-11-17T01:02Z), 019ff4e1 engine fix (f7c2, since 2026-11-16T23:16Z)

## 2026-11-17T01:04Z ACK 6dd48be2 parked
Option (c) noted: shipped bundle kept, fixes_staged/<6dd48be2>__tri2 stays without a REQUEST RELEASE. 019ff4e1 waits on f7c2. No PIDs running; DONE written.

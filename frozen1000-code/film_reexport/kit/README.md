# film fixer publish kit (film agent @ rss-fix-l4j; coordinator 00:34Z "one export per fix")
Use: on any fleet VM with the standard runtime (~/rss/isaac, robosimstudio, rss_real2sim_pipeline, isaac_doab):
    gsutil cp gs://rss-frozen1000-sync/film_reexport/kit/publish_fix.sh ~/publish_fix.sh
    bash ~/publish_fix.sh <sid> <local twin dir with scene.py> <local goal_used.json> [<fixes_staged dir>|released:<scene.py md5>]
- Exports the twin with the pinned film pipe (LATEST = filmtk_<md5>.tgz: live usd_export + film soft_contact patch; MANIFEST_<md5>.txt lists
  every file md5 and the shared usd_export it was built on), runs the film gates (rest, roundtrip, isaac_check, bag test, fallback ladder) and L1
  with YOUR goal on both the shipped and the new bundle.
- Publishes film_reexport/out/<sid>/ {isaac/, l1_base/, l1_patched/, VERIFY.json, status.json, ACCEPTED "<UTC> ..."} ONLY if the gates ACCEPT and
  L1 with your goal PASSES on the new bundle. Old out/ -> out_prev/<sid>/. VERIFY records base (fixes_staged dir / released md5), fr_l1_goal md5,
  l1_with_fixer_goal, bundle_scene_usda_md5, kit md5, live grader md5s (level1, doab_eval, twin_info, usd_export, isaac_check).
- Inputs are copied to film_reexport/kit_inputs/<sid>/<UTC>/ (twin/, goal_used.json); test results in film_reexport/verify_kit/<sid>/.
- KIT_DRY=1: everything except the out/ publish. Paired-goal scenes (film_reexport/tools_dist/wait_live.txt) are refused unless
  PUBLISH_PAIRED_OK='<who agreed, when>' (recorded in kit.log). One publisher per scene (claims_kit/<sid>).
- Exit 0 published / dry ok, 1 gates or L1 failed (nothing published), 2 bad input, 3 refused (held, busy, no film src), 4 infra.
- ~30-90 min, one Isaac process; local files only under ~/rss/fixkit/<sid>_<UTC>/ (delete when done).
- START CHANGE (2026-11-15 06:3xZ): if the fix changes the twin's START state (pre-packed bags re-draped with isaac_pack --start on the realistic
  film), pass the isaac_pack --start output dir: KIT_START=<dir with start_poses.json + goal.json (or start_film.json) + <bag>_points.npy>
  bash ~/publish_fix.sh ... . It is uploaded to kit_inputs/<sid>/<UTC>/start/, written into the fresh export before every gate with the
  evaluator's own writers (tools/fr_apply_start.py: level1.apply_deformable_points + level1.set_world_pose), and the gate then also needs
  start_change_applied and isaac_check strict_ok. VERIFY.json "start_change" = {start_change: isaac_pack_start, files {name: md5}, start_md5,
  bodies_written, deformables_written, scene_usda_md5_before/after, start_dir}. *_GATE_FAILED outputs are refused.
- KIT v3 (2026-11-15 07:4xZ, hardening; publish_fix.sh md5 in kit/publish_fix.sh.md5):
  * 4th argument BASE is MANDATORY: the fixes_staged dir of a twin-changing fix (must be <sid> or <sid>__*, with ACCEPTED), or released:<scene.py md5>
    for a pure re-export (refused if TWIN_DIR/scene.py has another md5, or if KIT_START is set).
  * Before any export the kit checks that TWIN_DIR IS the staged fix: equal to fixes_staged/<dir>/staged_twin/ if present, else equal to
    film src twin + the staging's DIFF.patch (if that patch applies). Mismatch -> REFUSED (exit 2). twin_info.json is ignored (generated cache).
  * KIT_CHECK_ONLY=1: run only these input/base checks (seconds) and print the generated patch path.
  * On publish it writes the complete release record into out/<sid>/VERIFY.json ("release_record", "verdict", "scene_usda_md5",
    "base_fixes_staged_dir", level1.release {run_utc, bundle_scene_usda_md5, goal_md5, goal_files_md5 (goal + every .npy), pass, stable, checks,
    graders_md5}) AND merges it into fixes_staged/<dir>/VERIFY.json (old file kept as VERIFY.json.prev_kit_<UTC>; replaced values in pre_kit_values).
  * It generates the unified DIFF.patch (diff -u twin/<f> staged_twin/<f>, new files from /dev/null) from film src twin -> TWIN_DIR into
    fixes_staged/<dir>/DIFF.patch (old one kept as DIFF.patch.prev_kit_<UTC> if different) and out/<sid>/DIFF.patch. Binary changed files are
    listed in VERIFY diff_patch_changed_files ('# binary: ...'); if the staging has no staged_twin/, TWIN_DIR is uploaded as staged_twin/.
  * verdict is always PASS: the kit publishes only when L1 passes AND is stable on the new bundle. L2-ONLY fixes are not published by the kit
    (ask the coordinator; the rule is a passing L1 on every published bundle).

## POOL MODE (kit v4, publish_fix.sh cca890cf, 2026-11-15)
  KIT_POOL=1 bash publish_fix.sh SID TWIN_DIR GOAL_JSON BASE      (combine with KIT_DRY=1 / KIT_START=<dir> / PUBLISH_PAIRED_OK as usual)
  * Caller side (your VM, ~1 min, no Isaac): runs all input checks + paired hold, generates DIFF.patch, holds B/claims_kit/<sid> as
    'kitpool:<job>', uploads inputs to kit_inputs/<sid>/<RUN>/, and posts jobpool/queue/4_film_kitpool_<sidtail>_<RUN>.md (Runner: bash,
    Result: self, Timeout 360). The script pins itself as B/kit/publish_fix_<md5>.sh and the toolkit tarball from LATEST.
  * Runner side: same script, same export + gates + L1 + out/ + staging VERIFY/DIFF.patch writes as a local run.
  * Result: jobpool/out/film/<job>/RESULT.md (DONE = published or DRY_ACCEPTED; FAILED rc 1 gates/L1, 2 input, 3 refused, 4 infra),
    kit.log + run.out beside it; bundle in out/<sid>/ (or verify_kit/<sid>/ for KIT_DRY). Re-runnable after Spot preemption.
  * Tested: GX011128 base __tri1 KIT_DRY on rss-pool-s3, 14:34-14:59Z, DRY_ACCEPTED (usda 139eb7bc, L1 5/5 vs shipped 3/5).

## kit v5 (2026-11-15 15:15Z, publish_fix.sh c12678de)
- On a real publish with a fixes_staged BASE, the kit now also writes into the staging:
  results/after/level1/level1_result.json (= the L1 result of the fixer goal on THIS bundle, l1_patched) and
  results/after/level1/goal_files_md5.json (goal_used.json + every .npy md5, scene_usda md5, goal md5, run_utc).
  An existing level1_result.json is kept as level1_result.json.prev_kit_<RUN>.
- Same code path in KIT_POOL=1 mode (the pool job runs this script, pinned as kit/publish_fix_<md5>.sh).
- v4 kept as kit/publish_fix.sh.v4_cca890cf.

## kit v6 (2026-11-15 17:16Z, publish_fix.sh 709f94ff, toolkit filmtk_6355aa7e)
- KIT_START fix (fg1 bug 16:25Z): tools/fr_apply_start.py (d87e65f4) now also writes the applied world pose of every manifest body whose
  pose the start moved (written bodies + rigid descendants) into manifest.json body_poses_xyz_xyzw, so isaac_check's t0 pose check
  compares against the new start. The old values + manifest md5 before/after are in start_change.json and VERIFY.start_change
  (manifest_poses_updated, manifest_max_move_m, manifest_poses_old, manifest_md5_before/after). isaac_check is unchanged.
  The apply timeout went from 900 s to 2700 s (GX011507_26a takes 21 min under load).
  Tested 16:30-17:15Z on l4j (05fb206e export + fg1's kit_inputs start): 6dd5c6df: 35 poses updated (max 54 mm), strict_ok true, start pose err 0.03 mm.
  GX011507_26a: 87 poses updated (max 0.27 m), start pose err 0.04 mm, no pose failures. Strict still false: destination_metal_15 drifts 24.6 mm at rest
  (rest_near_failures; relaxed ok). That is the start state itself, not the kit.
- Exporter hook passthrough: FR_EXPORT_MOD / FR_FILMRES_* env reach KIT_POOL jobs too (hooks are in the toolkit: tools/hooks/).
- NOTE: the export settle (RSS, --settle 100) is not deterministic for loose small bodies (same twin + pipe twice: GX 67/104 bodies >7.5 mm apart).
  A start made on one export is applied onto the next export; with this fix the manifest follows the start.
- v5 kept as kit/publish_fix.sh.v5_c12678de.

## Stacked films collapse at the export settle: per-twin contact parameters (2026-11-15 17:40Z)
Symptom: a stack of bag pockets / cards authored N mm apart starts coincident in the export (points z equal, restShapePoints keep the stack).
Cause: the export runs the twin's own RSS settle (--settle 100); the stack is held only by RSS self-contact, and that is set PER TWIN:
- rss.bag(..., material=replace(CANVAS, particle_radius=R), self_contact=True)  (SuperDex point_cloud_collider.radius = R, .self_contact)
- rss.sheet(..., material=replace(<cloth material>, particle_radius=R, thickness=h, shell=...))  (VBD cloth; contact thickness = 2R on a membrane)
- cells=(nx, ny): the contact samples sit on the mesh nodes.
Rules (robosimstudio_materials/bag.py section 1 and cloth.py contact_thickness):
1. R must cover the cell: on 10 mm cells R=1 mm let a flap fall through, 2 mm held it, 4 mm held it 4.4 mm up. Keep R >= ~0.2 x cell edge,
   or refine cells until it is. fc14daef: R=0.6 mm on ~14.5 mm cells; 8b05e381 loose_half cards (one sheet, 12 cards at 1.7 mm pitch): R=0.6 mm on ~17 mm cells -> both under-covered.
2. Layers rest one contact thickness apart (2R between a bag's own layers via bag_mesh gap; 2R between two membranes). Author the
   stack pitch >= that, or the settle pushes it apart (and pairs closer than 1.5R at rest are excluded from self-contact, so they never separate).
3. Leave self_contact=True on every bag/stack shell (bags default True).
So: raising R inflates the stack height (R is also the contact thickness); refining cells keeps R small but costs (quadratic in cells).
Pick the pair from the physical film thickness and the cell budget, record both in the twin notes. Check: the stack must survive
the settle (export, then diag_stackcollapse/scan.py on isaac/scene.usda prints collapsed pairs; B/diag/stackcollapse/).
If no (R, cells) pair gives a realistic stack at an affordable cost, that is an engine item (denser self-contact sampling in SuperDex/VBD) -> f7c.

## v7 (2026-11-15 17:55Z, publish_fix.sh 58feefcb3a6a7ab9870f1a187e3a747c): claim ownership + per-run evidence
- The kit claim (claims_kit/<sid>, content "kit:<RUN> <host>") is released ONLY if it still holds this run's id (generation-safe rm);
  a run whose claim was taken over (>3 h) leaves the new owner's claim in place and REFUSES to publish to out/ (exit 3).
- Gate evidence is per run: film_reexport/verify_kit/<sid>/run_<RUN>/ (was verify_kit/<sid>/, shared by all runs of a sid, so an
  obsolete run could wipe or overwrite a newer run's results). DRY results are there too.
- Runs started with v6 or older still release the claim unconditionally when they end.

## v8 (2026-11-16T03:45:15Z, publish_fix.sh c79215c0): fleet pairing check
The kit now refuses (exit 3, REFUSED: kit/fleet pipe mismatch) when kit/LATEST's MANIFEST shared_usd_export != the live fleet usd_export
(latest usd_export entry in gs://rss-frozen1000-sync/deploy/ledger/), or when the run host's shared usd_export is not synced to it.
Checked when posting (KIT_POOL caller), at run start, and again right before publish/dry-accept (a deploy landing mid-run stops the publish;
the gate evidence stays in verify_kit/<sid>/run_<RUN>/). VERIFY.kit.fleet_pairing records the check. After a deploy, wait until
kit/LATEST moves to a kit built on the new exporter, then rerun. Older script versions (v7 and before) do NOT check: use v8.

## Toolkit dfe49d9d (2026-11-16 05:10Z): base-L1 error fix (tri1)
tools/fr_one_test.sh 8dae19f6 / fr_one.sh 8069a19d: a BASE L1 result without 'checks' (error, e.g. 'Unmeasurable' because the base film lacks a prim
the fix adds) no longer raises KeyError in st(). It counts as 0/n (l1_not_worse holds), and VERIFY.level1.base_error records the error text.
An errored RE-EXPORT L1 is never accepted (l1_not_worse false; VERIFY.level1.reexport_error). Same pipe a49e46a7 / fleet 1b3999cc; publish_fix.sh unchanged (v8 c79215c0),
it takes this toolkit from kit/LATEST at run time.

## toolkit filmtk_bed4c94f (2026-11-16 ~10:00Z): bag drop regression gate
fr_one_test.sh / fr_one.sh: in the bag drop test an item that ends off the bag (off_bag / no_pose / non_finite) now ranks
below one that stays in the bag footprint (UNDER/through), so UNDER -> off_bag fails bag_test_not_worse, and it is listed in
`regression`. Also a regression: the item centre moves > 50 mm more (xy, start->end) than on the shipped bundle.
VERIFY.bag_drop_test.xy_move_m records both moves. (tri6, 019ff5d7 seg_2: UNDER -> off_bag 188 mm passed with regression=[].)
Pipe unchanged (a49e46a7 / fleet 1b3999cc). publish_fix.sh unchanged (v8).

## 2026-11-16 12:45Z toolkit filmtk_eb9190e3: bag drop test carries companions
tools/bag_test.py 4955aabe: when the drop/inside/inflate modes place an item, they now move the deformables attached to it (all their points) and the rigid
bodies jointed to it by the same rigid motion (recorded in the result as 'carried'). Before, only the item body was teleported. A partly bonded label
(tape-stick as-built, e.g. 019ff5d7 11/66 nodes) was left behind and threw the item (false off_bag). Drop verdicts on bundles with attached flaps or
jointed parts can change. Other bundles are unaffected.

## v9 (2026-11-16 19:0xZ, publish_fix.sh f9782eb8)
- KIT_POOL_BAND=<n>: pool priority band of the posted KIT_POOL job (default 4).
- Claim fix: a pool run counts its own post's claim ('kitpool:<this job> ...') as its own, and the takeover write is retried. A runner had killed that write,
  which would have made the publish refuse "claim no longer this run's".

## v10 (publish_fix.sh cb0cd890, 2026-11-16T21:25Z)
- Bug fix: the out/ copy listed isaac/ l1_base/ l1_patched/ status.json unconditionally; a run with no base L1 (no l1_base/) made gsutil fail
  -> rc 4 "copy to out/ failed" with out/ half-written (no ACCEPTED/VERIFY). v10 copies only the parts the run has, and on any copy failure
  restores the previous bundle from out_prev/ into out/ before exiting rc 4. No other change; pool jobs pin publish_fix_<md5>.sh as before.

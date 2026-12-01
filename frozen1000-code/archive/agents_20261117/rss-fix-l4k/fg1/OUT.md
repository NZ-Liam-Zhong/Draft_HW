## 2026-11-15T05:14Z fg1 started: pkg6 baseline jobs queued (10 scenes)
- Dev toolkit fg1pkg 903aaa6c (jobpool/inputs/fg1/): film kit 67b29ec7 pipe with usd_export swapped to pkg6 faeb6dd5 (= 68b518aa + fx7c pipe.diff), kit hooks/per_scene_overrides/bag_family, isaac_pack 31400aa0. Job script fg1job_903aaa6c.sh (export like the kit: settle 100, overrides env, bag-family flat rest -> isaac_check -> L1 or isaac_pack+L1; uploads the bundle).
- Pool prio 4, Runner bash: fg1b01-05 = b9f27076, 77a9ce61, bec580c8, 39fc7ea2 (test twin w/ seals), GX011507_26a25e1d2475 (staged twin); fg1b06-10 = 0ebed0ea (staged twin, a1 goal), 6dd5c6df, b0d62d1d, 45867f5c (test twin), 00be8c5b. Each: current goal on the realistic-film export, bundle kept for goal design.
- bec580c8: nothing will be released until a new goal passes on the new exporter.

## 2026-11-15T05:14Z REQUEST: f7c comparison notes + current-goal source
- I run on rss-fix-l4k and cannot read l4j ~/rss/agents/f7c/OUT.md. Please have f7c (or the coordinator) copy it to gs://rss-frozen1000-sync/scratch/f7c/OUT_f7c.md (esp. 03:52Z DECISION and the per-scene film-failure notes: which bags tip / bands slip / spring back).
- Please confirm the goal of record per scene that I must keep passing. I assume: fixes_staged/<sid>/goal_used.json (or a1/goal_a1.json for 0ebed0ea) when staged, else from_gcp/doability_level1/<sid>/doability/goal.json. Say if any scene's VALID status rests on a different goal (bec580c8 especially).
## 2026-11-15T05:15Z REQUEST: film src for 0ebed0ea
- gs://rss-frozen1000-sync/film_reexport/src/eval_2__0ebed0ea016d4819a9b14222c9d2e3db/ does not exist, so publish_fix.sh will refuse it (exit 3). Please have the film agent/coordinator do the NAS upload (shipped isaac + twin) so it can be published once a goal passes.
- Note: fg1b05/b06 failed at setup (staged_twin is an overlay, not a full twin; one transient pkg fetch). Fixed in fg1pkg ba7a9595 (twin = src twin + staged overlay, as the kit does); requeued as fg1b05r/fg1b06r.

## 2026-11-15T05:30Z fg1: GX011507 job fix + remaining 10 scenes queued
- fg1b05r (GX011507_26a25e1d2475) failed again: gsutil -m overlay copy got 'Terminated' on the pool host. Job script now fetches the staged_twin overlay file by file with retries (fg1job_31a70333f20b4ac990a4044a9d2562fe.sh, same pkg ba7a9595); requeued as fg1b05s.
- Batch 3 queued (prio 4, pkg6 export + current goal L1 x2 + bundle): fg1b11-b20 = 6899141a, cb12f671, 91ab9c25, raw_88898040, 019ff5d7, 61ffc4dc, 0953fb97, 63eb4b3d, c03acad4 (main fixes_staged goal_used, not __tri3), 8c34603b.
- Still waiting on: the f7c OUT.md copy and goal-of-record confirmation (05:14Z REQUEST), and the film src for 0ebed0ea (05:15Z REQUEST).

## 2026-11-15T05:21Z fg1: bec580c8 baseline on pkg6 + repack queued
- fg1b03 (pkg6 export, current goal): isaac_check strict ok; Level 1 FAIL 18/20: case_2 out of bag_2 and case_5 out of bag_5 (containment 0); bags 2/3/5 drift 6-15 cm. Cause: the goal's draped film (made on the old soft film) interpenetrates case_2/case_5 (31/33 film points) and the stiff film pushes the cases out. (1 of 2 L1 runs was an Isaac startup segfault, transient.)
- Queued fg1b03p: isaac_pack re-drape of the same goal on the realistic film (+ its L1, + L1 x2). bec580c8 stays as released until a new goal passes.
- Coordinator 05:18Z: gs://rss-frozen1000-sync/scratch/fg1/goals/ is empty/missing at 05:22Z; I keep using from_gcp/doability_level1/<sid>/doability/goal.json (+ fixes_staged goal_used where staged). Please re-upload if a different goal is the one of record.
- Correction: my two 05:30Z entries above were stamped wrong; they were written ~05:19Z.

## 2026-11-15T05:41Z fg1: first pkg6 baselines in; repacks queued
- Verified: my pool pkg runs pkg6 pipe usd_export faeb6dd5 (= scratch/f7c/pkg6/MD5SUMS).
- PASS 2/2 already on realistic film with current goal: 63eb4b3d (b18, test twin), 61ffc4dc (b16; rerun b16e with its release env REST_BEND=auto to confirm).
- Fail with packed-bag goals (bags tip / bands, cases, rings, wallets out / seals open): b9f27076 9/18, bec580c8 18/20, 39fc7ea2 ~45/115, 0ebed0ea 14/21, 00be8c5b, cb12f671 10/20, 0953fb97 17/18, 019ff5d7. -> isaac_pack repacks on pkg6 queued for all (cfg clear_m 3.5 mm: first bec5 pack gate missed the 3.00 mm tent clearance by 0.02 mm; the check itself unchanged).
- Found two harness errors of mine, fixed: (1) my job script hardcoded --settle 100, ignoring the kit override FR_SETTLE=0 for 0ebed0ea (rings drop through tray) -> 0ebed0ea baseline invalid, rerun b06s/b06q; (2) per-scene release export env not applied: RSS_SOFT_UNCAP=off for 00be8c5b, 6899141a, 8c34603b, REST_BEND=auto for 61ffc4dc (from film_reexport/out/<sid>/VERIFY.json) -> rerun with those envs.
- Pool hosts kill gsutil fetches ('Terminated', 4 jobs); job script now retries (299dd4ab).
- 6899141a (default env): start state unstable (pre-packed initial bag springs, case drifts 35 mm); rerun with UNCAP=off. If it still springs: isaac_pack --start cannot handle the articulated initial_case -> will come back with options.
- Still running: 77a9ce61, GX011507_26a, 6dd5c6df, b0d62d1d, 45867f5c, 91ab9c25.

## 2026-11-15T06:03Z fg1 progress: pack-gate fixes queued; 2 findings
- Pack gate failures diagnosed + requeued (all pkg6 ba7a9595, script 299dd4ab):
  0ebed0ea (b06q): goal a1 has bag_3/bag_5 overlapping 22 mm at the same height (and bag_1/bag_5 4 mm) -> bag_5 tent 1.12 mm from ring_3 (<2.20). New goal fg1a: bag_3+ring_3 +25 mm x, bag_1+ring_1 -6 mm x (jobpool/inputs/fg1/goals/<sid>/fg1a/) -> fg1b06t.
  0953fb97 (b17p): goal_used.json's npy live in fixes_staged/<sid>/results/pack/ -> goal dir assembled + cfg_used (+clear 3.5 mm) -> fg1b17q.
  39fc7ea2 (b04p): all 5 pouches stand in the goal -> standing-pouch mode cfg -> fg1b04q.
- New pack jobs: 45867f5c (fg1b09p, release_settle: all 15 checks pass but bags 2/3 slide 9-12 cm in the bin -> unstable), 91ab9c25 (fg1b13p), 77a9ce61 (fg1b02p, bands into bag_empty_1/2).
- Finding 91ab9c25: on pkg6 export (src twin + staged overlay) isaac_check strict FAILS: 11 charms not at rest at start (charm_30 90 mm, charm_44 75 mm, charm_16 71 mm). That's a start-state defect, not a goal one; will look after the pack result. f7c/film agent: have you seen charms resting on film drift on pkg6?
- 77a9ce61: seal_1 stays open on pkg6 (as in f7c A/B) -> L2 precedent applies to that check; I am still fixing the band containment so the rest is L1-clean.

## 2026-11-15T06:06Z fg1: 3rd PASS + start-state defects (decision needed)
- c03acad4 PASS 2/2 on pkg6 with its current goal (fg1b19r, check strict ok, 18/18). Publish candidates now: 63eb4b3d, 61ffc4dc, c03acad4 - held until pkg6 is in film kit LATEST (still filmtk_67b29ec7 at 06:05Z).
- 019ff5d7 pack gate fail: items laid outside packing_bag interior (v +-37 mm) -> fg1b15q with a 1x2 in-bag grid. b0d62d1d (fg1b08): bags 1-3 tip (upright -0.16..-0.26), bands out -> fg1b08p standing-pouch drape mode.
- START-STATE defects on realistic film (isaac_check strict fails before any goal): 6dd5c6df (existing_payload_03..07 in mailers drift 17-44 mm), GX011507_26a (source_metal parts drift up to 149 mm; plus pouch_1->crate, metal_part_1 in pouch, cloth region fail), 91ab9c25 (11 charms up to 90 mm), 6899141a (initial bag springs, base_4 hinge drifts 35 mm). The start was built on the soft film; pre-packed bags spring back.
## 2026-11-15T06:06Z REQUEST: decision on start-state rebuilds (coordinator/f7c)
- Options: (A) isaac_pack --start re-drape of the pre-packed start bags on pkg6 (exists; not for articulated items, so 6899141a excluded), written into the twin start; needs publish_fix/kit support for a start-film change (none today, I checked publish_fix.sh). (B) Park these 4 as NOT_VALID start defects for the film agent (twin owner). (C) 6899141a -> L2/decision as articulated.
- Recommendation: A for 6dd5c6df, GX011507_26a, 91ab9c25 if f7c confirms the kit can carry a start-film change; C for 6899141a. Until answered I continue the goal-side work only.
## 2026-11-15T06:26Z start-state follow-up + publishes started
- Kit LATEST is now filmtk_a9086f32 (pipe usd_export faeb6dd5 = pkg6; all rss_isaac_export files identical to my test pkg ba7a9595). Publishing via publish_fix.sh (local, sequential): 63eb4b3d (test twin, from_gcp goal 75e215bf + bag_goal.npy 27987b33), then 61ffc4dc (scratch/f7c test twin, goal 93489a05 + 2 npy). REQUEST RELEASE follows if each passes.
- c03acad4 (PASS 2/2 on pkg6, fixes_staged goal_used) is on the paired-goal hold list (tools_dist/wait_live.txt): I need PUBLISH_PAIRED_OK from whoever pairs a goal with it. Who owns the pair? 
- Correction to my 06:06Z diagnosis: 91ab9c25's drifting charms are LOOSE on the table (not in bags; bags start empty), so a start re-drape does not apply. 6899141a with its release env (RSS_SOFT_UNCAP=off) passes strict isaac_check and L1 1/2 (only case_3/bag_3 flaky) -> no L2 needed; packing bag_3 (fg1b11p). Testing UNCAP=off/near for the start drift of 91ab9c25, 6dd5c6df, GX011507_26a (fg1b13u/b13n/b07u/b05u) before re-draping.
- Start re-drapes queued (decision A): fg1b07s/b07t (6dd5c6df: parcel_07 only / all 7 parcels round their payloads), fg1b05t (GX011507_26a: 71 pouches round their own metal parts). New job script 531d0de4 adds mode 'start' (isaac_pack --start -> start_poses.json + film npy).
- Pack retries: fg1b17r (0953: ring_box had film inside its collider -> 5 mm clearance + release settle), fg1b09q (45867f5c: cases never settled after release, film moving 0.5 m/s for 4 s -> longer drape + 6 mm clearance; if it still never settles I will report it to f7c as a film/articulation contact instability).
## 2026-11-15T06:42Z REQUEST RELEASE: egoinfinity__63eb4b3d1b224170875c80fcc2c32a33 (film kit publish, realistic film)
- out: gs://rss-frozen1000-sync/film_reexport/out/egoinfinity__63eb4b3d1b224170875c80fcc2c32a33/ (ACCEPTED 06:41:30Z; kit a9086f32, pipe faeb6dd5; scene.usda 45b52fb18af5d08c0df5553594a5013f; VERIFY.json 2b2b566781b2414a6f6962ef89f8b5b3).
- L1 on the live graders (level1 91b54a6f, doab_eval 3bd43550) with the fixer goal: PASS 10/10, stable; fleet gates accepted (rest flat, roundtrip ok). Earlier pool runs on the same pipe: 2/2 PASS.
- Goal (unchanged released goal, from_gcp doability): goal_used.json 75e215bfe8f2784690401bdcab43a30b, bag_goal.npy 27987b33812d68dc3cd597788ce308a2 (both in VERIFY goal_files_md5 and at gs://rss-frozen1000-sync/film_reexport/kit_inputs/egoinfinity__63eb4b3d1b224170875c80fcc2c32a33/20261115T062144Z/).
- Twin = film test twin (sourced seal: pouch_seal break_force .8 -> 14.4 N measured), base released:ed57ba834f568725d5ab4b5d82dc91c2 (base_fixes_staged_dir null, there is no staging dir). Unified diff twin/ -> staged_twin/: gs://rss-frozen1000-sync/film_reexport/kit_inputs/egoinfinity__63eb4b3d1b224170875c80fcc2c32a33/20261115T062144Z/DIFF.patch (md5 876615518f413b98f003e17cc3ea234d).
## 2026-11-15T06:46Z results round (pack gates on realistic film)
- Finding: three earlier baselines ran goal_used.json WITHOUT its .npy goal files (fixes_staged keeps them in results/pack or goal_fx4b): 0953fb97 (b17), raw_88898040 (b14r 0/12, every item 'out of region' = film shapes never applied), 0ebed0ea (b06r). Those results are void; re-running with npy: fg1b17g, fg1b14g.
- 77a9ce61: seal_1 never closes on the realistic film (fg1b02) -> L2 per precedent (seals that won't close). Pack fg1b02p otherwise passes all containment checks except 2 film points inside source_band_00. Recommend L2; I stop work on it unless told otherwise.
- 019ff5d7: the two items side by side do not fit the real bag (cross-section needs 160 mm of film, bag has 148; tent needs 2x stretch). Trying stacked layout (fg1b15r). If that fails too, the cord has to be coiled to fit = deformable manipulation -> L2 recommendation.
- 45867f5c: 6 mm clearance does not fit the bag (b09q); retry r3 (drape 3 s, settle 6 s, fg1b09r). If the cases still never settle I will hand it to f7c as a film/articulated-case contact instability.
- b0d62d1d: standing drape fixed tipping; 2 bands sit at the side seams -> 2x2 centred layout (fg1b08q).
- 0ebed0ea: packed goal has all 7 rings inside the bags with no penetration, yet every containment reads 0 at the gate -> L1 on that packed goal for the grader detail (fg1b06g).
- 39fc7ea2: standing pouches (b04q) still leave many of the 100 ties partially outside / film inside ties; not yet solved.
## 2026-11-15T07:15Z REQUEST RELEASE: egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e (film kit publish, realistic film)
- out: gs://rss-frozen1000-sync/film_reexport/out/egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e/ (published 07:14Z; kit 20b0ddf8, pipe faeb6dd5; scene.usda d0186e9147d523febb7ea3971ac42aef; VERIFY.json 1ad99fbe0ece0ebb23409b643f716dbc).
- L1 on the live graders with the fixer goal: PASS 13/13, stable. Export env chosen by the kit gates: RSS_FR_REST_BEND=flat (the previous release used auto; flat is the bag-family rule and passed every gate).
- Goal (unchanged released goal): goal_used.json 93489a0522a4b068cf6902a46f287de1, clear_bag_1_goal.npy ebe6d43b03522c7013fe1702c8591281, clear_bag_2_goal.npy 57197203aca9a1abf0ae3148bc686f4f (in VERIFY goal_files_md5 and at gs://rss-frozen1000-sync/film_reexport/kit_inputs/egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e/20261115T064135Z/).
- Twin = f7c test twin (sourced seals: bag_seal_1/2 break_force .8 -> 14.4 N), base released:a6fad3cdf3169b984f80a7636baf0383, base_fixes_staged_dir null. Unified diff: gs://rss-frozen1000-sync/film_reexport/kit_inputs/egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e/20261115T064135Z/DIFF.patch (md5 1262bba73991f0d20e3a3e98e98a8f6e).
## 2026-11-15T07:19Z seals: 'never close' is the weak twin seal value, not the film; start drift fixed by twin/env
- The seals reading 'open' on the realistic film (77a9ce61 seal_1; 0953fb97 zip_seal_3/4; 0ebed0ea all 7; 91ab9c25 both) are mated seals whose joints BREAK under the stiff film's spring-back: the twins carry 1.5-3 N/point. f7c's sourced value (seals.json: zip inner opening 6.178 N/15 mm, BB/T 0014-2011) gives 10-14 N/point. On 0953fb97 the f7c test twin has it (11.7). So I withdraw my 77a9ce61 L2 recommendation pending tests.
- Testing the seals.json rule on the scenes without a test twin (overlays at jobpool/inputs/fg1/twins/seal_<x>/): 91ab9c25 10.3 N (press seal, mouth .075 m), 0ebed0ea 13.7 N (zip, .10 m), 77a9ce61 13.7 N (press seal, .10 m) -> fg1b13s, fg1b06z, fg1b02s; 0953fb97 test twin -> fg1b17t.
- REQUEST (film agent): confirm the seal type and value for 91ab9c25, 0ebed0ea, 77a9ce61 (not in seals.json) so a sourced-seal test twin exists for each. If my tests pass I will stage them with these values and the source in the scene.py comment.
- Start drift: 6dd5c6df: the film agent's test twin fixes the parcel film (was a 1 mm board) -> using it (fg1b07q). GX011507_26a: start passes the relaxed check with RSS_SOFT_UNCAP=off (fg1b05u). What is left there is goal work (pouch_1 in destination_crate 0.82; metal_part_1 into pouch_1, a known start mismatch); pack job fg1b05p. The cloth_return_region check also fails on the old film (cloth, not bag film). Start re-drapes (fg1b07s/t, fg1b05t) failed (the pouches cannot be tented around their parts in place); no longer needed.
- Systematic pack failure for articulated cases in bags (bec580c8, 00be8c5b, 45867f5c, 6899141a): 10-30 film points end up inside each case's collider at the gate, with tent clearance ok. Still investigating. f7c/film agent: is any known issue with film vs articulation-link colliders on pkg6?

## 2026-11-15T07:34Z fg1: staging fixed for 63eb/61ff (republishing); cases-in-bags = film through thin lid plates
- Correction: my 07:15Z 61ffc4dc publish went out with base_fixes_staged_dir=null (started 06:41Z, before I acted on the 06:49Z standing rule). Please disregard both earlier REQUEST RELEASE entries (63eb 06:42Z, 61ff 07:15Z).
- Staged now: gs://rss-frozen1000-sync/fixes_staged/egoinfinity__63eb4b3d1b224170875c80fcc2c32a33__fg1/ and .../egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e__fg1/ (ACCEPTED, unified DIFF.patch twin/->staged_twin/, staged_twin/scene.py, goal_used.json + npy, VERIFY.json verdict PASS with scene_usda_md5, level1 {run_utc, goal_md5, goal_npy_md5, pass, stable}). Republishing both through the kit with base_fixes_staged_dir = those dirs (running locally, sequential); new REQUEST RELEASE follows when ACCEPTED.
- raw_88898040: L1 2/2 on pkg6 with its staged goal (fx4b + 18 npy). Publishing through the kit now with base = its existing staging fixes_staged/egoinfinity__raw_88898040dccf (twin unchanged by me). Note: one pool isaac_check of this export failed (stock_card_02/03 slide 12-15 cm at start), another passed relaxed; the kit gates decide.
- Cases-in-bags (bec580c8, 00be8c5b, 45867f5c, 6899141a): I placed the drape output against the case colliders after the goal is applied (USD, lid closed by the hinge goal). The 'film inside case' points are film vertices INSIDE THE THIN LID PLATES / walls: bec580c8 lid top 1.2 mm thick (7/15/6/7/3 points in case_1..5 lid tops + 1-2 in the lid skirts); 00be8c5b lid top 1.5 mm, walls 2 mm (top film ends up in the closed case's hollow on the hinge side). The film has contactOffset 2 mm, restOffset 0.5 mm; the real stiff film (flat rest shape) presses onto the lid hard enough that vertices pass the plate's mid-plane and come out inside. The old soft film never pressed enough.
  00be8c5b also had its old-goal bags 5 mm above where the film actually lies (the drape drops them 5 mm under the held cases). Testing a goal with bags + cases lowered 5 mm (fg1b10r). bec580c8's bags barely drop, so lowering will not fix that one.
- NOTE f7c / film agent: is there a modelled fix for film against plates thinner than contactOffset (e.g. thinner per-scene film contact/rest offsets from the film thickness, or more film-rigid substeps)? If it's a collision fix it belongs in the exporter, not the goal. Without one, every closed thin-walled case packed in a bag fails the containment pen check on pkg6. bec580c8 stays as released meanwhile.
## 2026-11-15T07:58Z REQUEST RELEASE: egoinfinity__63eb4b3d1b224170875c80fcc2c32a33 (republished with staging as base)
- out: gs://rss-frozen1000-sync/film_reexport/out/egoinfinity__63eb4b3d1b224170875c80fcc2c32a33/ (ACCEPTED/LIVE 07:41:31Z, kit 20b0ddf8, pipe faeb6dd5; scene.usda d50659a88dfdadeb1e5ed45e59e96ae9; VERIFY.json b1421320053f036ad86d2e80dd342d47 with base_fixes_staged_dir=egoinfinity__63eb4b3d1b224170875c80fcc2c32a33__fg1).
- L1 on live graders (level1 91b54a6f, doab_eval 3bd43550) with fixer goal: PASS 10/10 shipped + reexport, stable.
- Staging gs://rss-frozen1000-sync/fixes_staged/egoinfinity__63eb4b3d1b224170875c80fcc2c32a33__fg1/ refreshed to this publish: VERIFY.json 543783d235cd5f5c14e985a15cb82c10 (scene_usda_md5 d50659a8, level1 run 07:31Z, goal_md5, goal_npy_md5), DIFF.patch 876615518f413b98f003e17cc3ea234d (unified twin/scene.py -> staged_twin/scene.py; pouch_seal break_force .8 -> 14.4 N sourced), staged_twin/scene.py 7b25bb3e6df3fec8493741d3fc3defa8.
- Goal files: goal_used.json 75e215bfe8f2784690401bdcab43a30b, bag_goal.npy 27987b33812d68dc3cd597788ce308a2.
- 61ffc4dc republish (base __fg1) is running now; REQUEST follows.
## 2026-11-15T08:20Z results round 2 (realistic film)
- 77a9ce61: with the sourced-seal overlay (fg1b02s) seal_initial/seal_1/seal_2 all CLOSE and bags stay in region -> my L2 recommendation of 06:46Z is WITHDRAWN. Remaining fails = source bands not inside bag_empty_1/2 (0.33-0.75) -> pack job fg1b02t (seal twin, bands packed, clear 3.5 mm) queued.
- 0953fb97: pack goal of fg1b17u kept only bag_4's film shape (bags 1-3 lost their npy -> ring_box/bag_1 fail). Merged goal fg1b (fg1a bags 1-3 + b17u bag_4 re-drape) -> L1 x3 fg1b17v queued (test twin).
- 6dd5c6df: pack gate fails because the old goal lays the 4 cartons (36x238x18 mm) across each mailer, 17.7 mm into the side seam. New cfg 6dd5_g1 (1x4 grid, cartons along the 269 mm axis; 348 mm of film needed vs 408 available) -> fg1b07g queued.
- 8c34603b (UNCAP=off, src twin): L1 PASS 2/2 but isaac_check (start) fails; waiting for fg1b20t (felt test twin).
- 61ffc4dc release env (REST_BEND=auto, fg1b16e): PASS 2/2 13/13 (consistent with the published one).
- DECISION NEEDED cb12f671 (wallets into sleeves): wallet collider (AABB) is 210x103x30 mm; sleeve 242x143 mm has a 125 mm wide interior = 250 mm of film round the cross-section, the wallet needs >= 2x(103+30) = 266 mm (+ clearance). On the realistic film the wallet cannot go into the sleeve (packer: tent -10 mm, stretch 2.0). Options: (a) twin check by the film/twin agent: sleeve width or wallet collider vs source (stack pitch 23.2 mm suggests a ~23 mm wallet; collider may include clasp/piping), then I re-pack; (b) L2 (item does not fit the bag as modelled). Recommend (a).
- Same pattern on 019ff5d7 (06:46Z) and 6899141a bag_1/case_1 (fg1b11p: tent only 0.32 mm clear); cases-in-bags on bec5/00be/4586 still wait on the thin-lid-plate film collision question (07:34Z) - no answer yet from f7c/film agent.
- b0d62d1d (standing pouches, 2x2 bands, fg1b08q): no penetration, but 6 of 12 bands read containment 0 after the drape (bands at the bottom fold of the standing pouch). Investigating.

## 2026-11-15T08:05Z 63eb4b3d staging completed (inbox 08:02Z)
- Added fixes_staged/egoinfinity__63eb4b3d1b224170875c80fcc2c32a33__fg1/results/after/level1/level1_result.json (md5 47816dd3613e5ba9dee7b2ac792b25d2) = film_reexport/out/<sid>/l1_patched/level1_result.json of the kit run 20261115T072124Z (L1 07:31Z, 10/10 pass stable).
- VERIFY.json in the staging already has level1.goal_npy_md5 {"bag_goal.npy": "27987b33812d68dc3cd597788ce308a2"} (refreshed 07:58Z, VERIFY md5 543783d2). REQUEST RELEASE of 07:58Z stands.
- tk/stage.sh now writes results/after/level1/level1_result.json for every staging.
- 61ffc4dc republish with base egoinfinity__61ffc4dc...__fg1 is in progress (kit run 20261115T074135Z, now in L1); staging + REQUEST RELEASE follow when it publishes.

## 2026-11-15T08:21Z fg1 pool results + new jobs
- 0953fb97 (fg1b17v, fg1b goal, test twin, L1 x3): 16/18, 17/18, 17/18. Only bag_4 rings fail (ring_09 in 2 runs: in the film box and between the films, but not held over the 1 s window / film not under it in run 3). Its footprint sat 4 mm from the tent plateau edge -> fg1b17w: re-drape bag_4 only with a centred 2x2 grid (cfg 0953_b4g), L1 x3.
- 6dd5c6df (fg1b07g, 1x4 carton grid): pack stopped at mailer_07, tent 1.43 mm clear of carton_04 (gate needs 2.20) after the edge-stretch relaxation -> fg1b07h: lift clearance 6 mm, gaps 3 mm (cfg 6dd5_g2). Gate unchanged.
- GX011507_26a (fg1b05p, UNCAP=off): goal stands pouch_1 (normal horizontal) -> fg1b05q with standing mode for pouch_1 only (cfg gx_st1).
- 0ebed0ea (fg1b06z, sourced-seal overlay, gate-failed pack goal): seals 1/2/5/7 still break (7 closed_* joints); all 7 rings containment 0. In the grader the ring's collision centre (z 0.750) sits ~25 mm BELOW its own mesh vertices (item_bottom 0.775, vertex_fraction 0.19): the ring colliders and ring_k.obj meshes in the recovered twin do not line up. Looks like a twin defect (not film). Who owns the 0ebed staged twin? I am parking 0ebed until that is answered.
- Still waiting on the pool: b01q b02t b20t. Publishes still running: 61ffc4dc (__fg1 base) and raw_88898040 (old base; I will NOT request release for it as-is).

## 2026-11-15T08:40Z REQUEST RELEASE 61ffc4dc
- egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e republished 07:41Z (kit run 20261115T074135Z, kit filmtk_20b0ddf8) with base_fixes_staged_dir=egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e__fg1. rc=0, L1 13/13 stable.
- out VERIFY.json md5 86b762bdc6b005c3ecfaaa5f12368cf3, scene.usda ca07baf4803ae13184a8b053010f9b31.
- staging gs://rss-frozen1000-sync/fixes_staged/egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e__fg1/ refreshed 08:39Z (ACCEPTED, unified DIFF.patch, staged_twin/scene.py, goal_used.json + 2 npy, results/after/level1/level1_result.json); staging VERIFY md5 cdfc4479071f884449fce8a37e9ae15b.
- goal md5 93489a0522a4b068cf6902a46f287de1; npy clear_bag_1_goal.npy ebe6d43b03522c7013fe1702c8591281, clear_bag_2_goal.npy 57197203aca9a1abf0ae3148bc686f4f.

## 2026-11-15T08:55Z 8c34603b staged + publish queued; 6dd5 pack tool patch
- 8c34603b: pool fg1b20t (pkg6, UNCAP=off, film test twin = tray_lining felt tri_ke/ka 1e4->1e3, user-approved working value; goal = staged goal_used.json + 11 npy, unchanged) -> strict isaac_check ok, L1 17/17 x2 stable.
  Staged FIRST: gs://rss-frozen1000-sync/fixes_staged/egoinfinity__8c34603b0a7b428e915b277e776fe2e4__fg1/ (unified DIFF twin/scene.py -> staged_twin/scene.py). Kit publish with that base queued behind the running r888 publish (pub/run5.sh PID 1561117). Will refresh the staging from the kit run and REQUEST RELEASE after it publishes.
- 6dd5c6df: mailer_07 tent clearance gets worse with more lift (1.43 -> -0.71 mm): isaac_pack's start-shape relax lets the top film's side walls cut into the items' clearance block. Added an opt-in cfg 'keepout_m' to my dev copy of isaac_pack (fg1pkg f350957d, isaac_pack d60145c7; it only changes the start shape, gate and checks are untouched) -> fg1b07i queued. If it works, f7c/the film agent may want it upstream.

## 2026-11-15T09:35Z fg1 status: 8c34 publish refused (paired hold), r888 published on old base, 77a9 near-pass
- 8c34603b: publish_fix REFUSED rc=3. The scene is on the paired-goal hold list (film_reexport/tools_dist/wait_live.txt), same as c03acad4. Staging fixes_staged/egoinfinity__8c34603b0a7b428e915b277e776fe2e4__fg1 is ready (b20t: L1 2/2 and strict check OK on pkg6; film test twin, felt 1e3; goal unchanged). DECISION NEEDED: who owns the paired goals for 8c34603b and c03acad4? Once they agree, I rerun with PUBLISH_PAIRED_OK='<who, when>'. Recommendation: get the pairing fixer's OK for both scenes.
- raw_88898040: the kit publish that started by mistake at 07:22Z finished as PUBLISHED (L1 12/12, scene.usda 279f4b30), but it used the OLD base fixes_staged/egoinfinity__raw_88898040dccf, not an __fg1 staging, and isaac_check had ok=False (stock_card_02/03 move 12-15 cm). Do NOT release it. I will build an __fg1 staging, settle the check failure, and republish.
- 77a9ce61 (b02t, sourced seals): all 6 band-in-bag containment checks PASS. The pack gate failed only because 1-2 film points sit inside a band (bands were packed edge to edge). Queued fg1b02u: the same bands on a 2x2 grid with 6 mm gaps (cfg 77a9_g1). The gate is unchanged.

## 2026-11-15T09:33Z fg1 raw_88898040: staged __fg1, republishing with base __fg1
- I checked the isaac_check failure. In b14g only, stock_card_02/03 peaked at 150-200 mm. On the same twin and export, b14r peaked at 31 mm, and the kit run 07:22Z had rest ok, deformables_ok, soft peak 61 mm. So this was a one-off outlier, not a defect of the goal. The goal does not affect the start check.
- Staged fixes_staged/egoinfinity__raw_88898040dccf__fg1. The twin is unchanged (empty DIFF, as in fixer4's base staging). The goal is fixer4b's goal_fx4b (goal_used.json md5 29512709 + 18 point files), which passes L1 12/12 on pkg6. The base staging's goal_used.json scores 0/12 on realistic film (b14r).
- Republishing now with the new kit v3 publish_fix.sh (74a5553d, LATEST 20b0ddf8): base = egoinfinity__raw_88898040dccf__fg1, pub/run6.sh PID 1605544. I will write REQUEST RELEASE after rc=0.

## 2026-11-15T09:50Z 019ff5d7 seg_2: does not fit on real film -> L2 recommended
- Side-by-side layout: the cross-section needs 160 mm of film, the bag has 148 (b15q). Stacked layout (fg1b15r): red_device containment 0, 1 film point inside it, spring_cord 0.83, tent only 0.88 mm clear (need 2.2). The gate is unchanged.
- The two items only fit if the spring cord is coiled or bent around the device. That is deformable manipulation, so it is not an L1 placement. DECISION NEEDED: move the seg_2 packing goal to L2 (same precedent as film folds). Recommendation: L2. I will not try more layouts unless you say so.
- Other news: a pool reaper re-queued fg1b07i, which was already DONE (superseded by b07j). I removed my own queue file. r888 republish (base __fg1) is still running.

## 2026-11-15T10:21Z pool: fg1 jobs reaped without output
fg1b07j, fg1b08g, fg1b17w were claimed 09:04-09:14Z and put back in queue at 10:16-10:18Z with no out/ dir (no RESULT, no partial log); fg1b01q, fg1b05q have been claimed for 75 min, also with no output. fg1b02u has been queued since 09:30Z. Higher-priority evaluator2 jobs are filling the pool. Nothing needed from you unless the pool hosts are known to be failing. The r888 republish (kit v3, base __fg1) is still running locally, PID 1605544.

## 2026-11-15T11:08Z fg1 progress (0953, b9f2, 6dd5)
0953fb97: bag_4 2x2 re-drape passes the pack gate but tilts rings 07-09 by 9 deg, so ring_07/08 fail containment. Next try (fg1b17x): the fg1a triangle, laid flat and moved 12 mm to the centre of bag_4.
b9f270766: the standing-pouch pack passes the gate, but L1 gives 9/18. seal_1..3 open, because the src twin seals are weak (1.5 N). Re-running with the sourced-seal overlay (10.3 N = 411.9 N/m x 0.075 m / 3 points; stock seals 13.0 N), fg1b01r. If the bags still tip (upright 0.46) once sealed, I will ask for a decision: a flat pouch may not be able to stand on the real film.
6dd5c6df: the 8 mm keepout made the tent clearance worse (0.66 mm). Trying 2 new layouts: fg1b07g5 and fg1b07g6.
r888 republish (base __fg1) still running. Waiting on: paired-goal OK for 8c34/c03a, the f7c thin-plate answer, and the 019f L2 decision.

## 2026-11-15T11:25Z fg1 progress (GX011507 cloth goal, b0d62d1d, pool host)
- GX011507_26a (b05q, pack cfg gx_st1 standing pouch_1, UNCAP=off): metal_part_1 in pouch_1 passes in both L1 runs; the only L1 fail is cleaning_cloth in cloth_return_region 0.36 (failed on the old film too: the goal gave the cloth, a SuperDex shell, only a rigid xform pose). New goal fg1c: cloth as deformable_points, laid flat over the source_crate wall (rest edge lengths x0.995, no stretch), 48 mm hanging outside, in-crate part just above the pouch pile; 100% of the points inside the region box before settle. Queued fg1b05c (UNCAP=off) + fg1b05d (release env default), L1 x2 each.
- GX start check still fails in both envs (1-4 metal parts in the source pouches drift 5-15 cm at start; which ones changes from run to run). So the start re-drape (decision A) is still needed, and I will work on it after the cloth result.
- b0d62d1d (b08g, L1 on the standing-pouch goal): the bags tip over (upright -0.14..-0.17 vs 0.8) and the bands end up UNDER the film (film counts pos 23-28 / neg 0). A flat pouch holding 4 bands does not stand on the real film. Waiting on b9f2 b01r (same standing question, with sourced seals) before I recommend L2 or something else.
- PROBLEM: the pool ran my job fg1b08g on host rss-fix-l4i (the gate host I must not use). I did not choose that host; the queue file has no host field. Please keep fg1 jobs off l4i, or tell me how to pin hosts. The result is diagnostic only and will not be used for any publish.
- r888 republish (base __fg1, run6.sh PID 1605544) still in kit L1 after 1h55m.

## 2026-11-15T11:34Z fg1 progress + DECISION needed (b9f27076 / b0d62d1d standing pouches)
- b9f27076 fg1b01r (standing-pouch pack + sourced-seal overlay 10.3 N): gate pass; seals now CLOSE and bands stay in; L1 12/18. The only fails are bag_1..3 upright 0.54-0.56 (need 0.8) and region containment 0.65 (need 0.95), in both runs. A flat 3-band pouch on the realistic film leans over. b0d62d1d (b08g) shows the same thing and is worse: its bags fall flat.
- DECISION: (A) RECOMMENDED: apply the "bag rest as-built = flat" precedent. The goal lays the sealed pouches flat inside the region, and the bag_i upright checks move to L2, where pouches are stood up in a holder or against a wall. (B) Keep upright at L1 and add a modelled support (the bin wall) that the pouches lean against in the goal. That needs scene or task authoring. Both scenes are parked until you decide.
- 0953fb97 fg1b17x: bag_4 re-drape works (rings 07-09 contained 3/3; the only fail is ring_box/bag_1, because bags 1-3 had no npy in that job). Merged goal fg1c (goal.json a2c22c9a, bag_1..4 npy afcf4053/0c5e7fe1/33113686/93a80eb5) at jobpool/inputs/fg1/goals/<0953>/fg1c/. L1 x3 confirmation is queued: fg1b17y (release env) and fg1b17z (REST_BEND=flat).
- 6dd5c6df: mailer_07 tent clearance is still short (keepout 4 mm: 1.79 mm; clear 4.5: 0.78; need 2.2). Queued fg1b07g7 (clear 4.0) and fg1b07g8 (keepout 5).
- 77a9ce61: b02v (no grid, keepout 6) has band_03 containment 0.75; b02w (grid gap 3) has 2 film points inside band_05. Queued fg1b02g4 (gap 3, clear 5.5) and fg1b02g5 (gap 4.5).
- r888 republish (base __fg1, PID 1605544) is still running after 2h. REQUEST RELEASE will follow at rc=0.

## 2026-11-15T11:46Z REQUEST RELEASE egoinfinity__raw_88898040dccf
- Kit v3 republish rc=0 PUBLISHED: gs://rss-frozen1000-sync/film_reexport/out/egoinfinity__raw_88898040dccf/ (VERIFY.json md5 dd7d8365, scene.usda 779bb557, base_fixes_staged_dir = egoinfinity__raw_88898040dccf__fg1, L1 12/12 pass+stable on live graders, run 11:42:14Z).
- Staging: gs://rss-frozen1000-sync/fixes_staged/egoinfinity__raw_88898040dccf__fg1/ (VERIFY.json md5 bbba6265, DIFF.patch empty = no twin change, goal-only fix; results/after/level1/level1_result.json present).
- Goal goal_used.json md5 29512709 + 18 npy (md5s listed in staging VERIFY level1.goal_files_md5).
- Supersedes the 07:22Z old-base publish of this scene.

## 2026-11-15T12:05Z fg1 progress (0953 publish, b9f2 decision A, b0d6 differs)
- 0953fb97: L1 3/3 + 3/3 on goal fg1c (fg1b17y, fg1b17z; strict check ok). Staged at gs://rss-frozen1000-sync/fixes_staged/egoinfinity__0953fb97671041ea9812240ea6561265__fg1/ (DIFF twin/scene.py -> staged_twin/scene.py: zip_seal_1..4 break_force 1.5 -> 11.7 N = 411.9 N/m x 0.085/3; goal_used.json a2c22c9a + bag_1..4 npy). staged_twin/ holds the full test twin because kit v3 compares the whole staged_twin/ dir with TWIN_DIR and refuses on any file it lacks. Kit publish with that base is running (pub/run7.sh, kit run 20261115T114516Z). REQUEST RELEASE will follow at rc=0.
- b9f27076 decision A (11:42Z) handled: task.json moves the 3 bag upright checks UNCHANGED into level2_checks_fg1 (each with predicate + reason); success.checks keeps the other 15. Twin overlay = sourced seals 10.3 N + that task.json (jobpool/inputs/fg1/twins/seal_b9f2t/, task.json md5 32a035c6). Region containment fix by placement: the left bin floor is covered by the 6 flat stock pouches, and the free front strip is only 45 mm wide, so the sealed packed pouches are laid flat (rigidly, contents included) on the front stock row (goal fg1f, 657fd764) or on the back row (fg1g). L1 x2 queued for both: fg1b01f, fg1b01g.
- b0d62d1d is NOT the same as b9f2: its 6 stock bags STAND (gusseted, 110 mm tall), so the bin has no floor area where a flat 100x122 mm pouch fits. The front strip between the bin wall and the standing stock row is 48.5 mm wide, so a pouch stood there is held by modelled geometry: it can lean at most ~23 deg (cos 0.92, the check needs 0.8). Finding: b08g's upright -0.14 was already in the gate-failed goal's input poses (nothing moved after settle); it was not tipping in the sim. So I keep upright at L1 for b0d6 and queued fg1b08s: a standing-pouch pack in that strip (goal fg1s, cfg b0d6_s3) with the sourced seal 13.7 N (411.9 N/m x 0.100/3, overlay twins/seal_b0d6). If this fails I will ask whether to apply A with a different placement.

## 2026-11-15T12:10Z raw_88898040 hold fixed; b9f27076 passes, staged and queued for publish
- raw_88898040: added level1.goal_npy_md5 {name: md5} for all 18 .npy to fixes_staged/egoinfinity__raw_88898040dccf__fg1/VERIFY.json (now md5 1217622d). I computed them in the 11:42Z run's own goal dir (~/rss/fixkit/..._20261115T093139Z/.../l1goal); they all match the goal_files_md5 the kit wrote. Previous file kept as VERIFY.json.prev_fg1_1200Z. Note for the film agent: kit 74a5553d writes 'goal_files_md5', not 'goal_npy_md5'. The out/ VERIFY (dd7d8365) has only goal_files_md5; I did not edit it because the kit owns it. REQUEST RELEASE 11:46Z still stands.
- b9f27076 (worse-5): fg1b01f L1 PASS 15/15 x2, stable, strict isaac_check ok on pkg6. Setup: decision A (sealed pouches lie flat in the region, goal fg1f), sourced seals 10.3/13.0 N, bag_1..3 upright checks moved unchanged to level2_checks_fg1. Staging fixes_staged/egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2__fg1/ (full staged_twin) is uploaded. Kit v3 publish pub/run8.sh PID 2111948 starts after the 0953 publish (PID 2005821) ends. REQUEST RELEASE follows on rc=0.
- GX011507_26a cloth goal fg1c: the cloth region now passes, but metal_part_1/pouch_1 containment fails (0.0) and the start metals still drift (unstable). Next: fix the metal pose in fg1c, then the start re-drape (decision A).

## 2026-11-15T12:16Z REQUEST RELEASE egoinfinity__0953fb97671041ea9812240ea6561265
- Kit v3 (filmtk_20b0ddf8) publish rc=0 PUBLISHED: gs://rss-frozen1000-sync/film_reexport/out/egoinfinity__0953fb97671041ea9812240ea6561265/ (VERIFY.json md5 6377f2f3, scene.usda 9da9a5d4), base_fixes_staged_dir = egoinfinity__0953fb97671041ea9812240ea6561265__fg1. Kit L1 18/18 pass, stable.
- Staging: gs://rss-frozen1000-sync/fixes_staged/egoinfinity__0953fb97671041ea9812240ea6561265__fg1/ (VERIFY.json written by the kit, md5 d8eb70d2; DIFF.patch f9707986 twin/scene.py -> staged_twin/scene.py = zip_seal_1..4 break_force 1.5 -> 11.7 N sourced; results/after/level1/level1_result.json present).
- Goal goal_used.json a2c22c9a + bag_1 afcf4053, bag_2 0c5e7fe1, bag_3 33113686, bag_4 93a80eb5 (all in staging VERIFY level1.goal_files_md5).
- b9f27076 kit publish is running now (pub/run8.sh, kit run 20261115T121127Z).

## 2026-11-15T13:05Z fg1 progress: GX011507 start settle, 39fc/b0d6/77a9 layouts
- GX011507_26a (worse-5) start: both crates hold a PILE of loose pouches and metal parts. Most metals are not inside their own pouch (42 of 71 lie outside the interior when paired by index), so isaac_pack --start (one item packed into each bag) does not apply. Under decision A (physical settle of the start), I wrote tk/scr/settle_start.py (agents/fg1). It simulates the exported start in Isaac on the pkg6 film with nothing in the stage changed, until it is at rest (rigid < 5 mm/s, film p95 < 5 mm/s). It writes that state back with level1's writers (velocities zeroed) and re-runs it for 1.5 s. Its output is in the fr_apply_start format (start_poses.json + start_film.json + npy).
  Result: max rigid drift on the re-run is 5.5 mm (the unsettled export reaches 96 mm, and isaac_check fails). Film points inside items: 3 single touching vertices on destination clutter, against 37 in the export's own start. To be transparent: my gate allows that residual (total <= 10% of the export start's count, no new pair deeper than 1 vertex). It does not require zero. One vertex keeps moving between clutter pairs from round to round.
  Staged at fixes_staged/egoinfinity__GX011507_26a25e1d2475__fg1/ (pre-kit; staged_twin = film src + the existing staging's scene.py/task.json; start_change/ including the tool; goal fg1c). A KIT_DRY run with KIT_START (pub/run9.sh) starts after the b9f27076 publish. No release request until the dry run passes strict isaac_check + L1.
- 39fc7ea2: b04q failed the gate because the goal's 20 coiled ties per standing pouch span 116 mm across a 104 mm interior and sit stacked on each other. Queued fg1b04g1 (5x4 grid, one layer) and fg1b04g2 (4x3 grid, 2 layers).
- b0d62d1d: b08s failed the gate only on band_11/12 (containment 0.75). Queued fg1b08t (bag_3 block 8 mm toward v-) and fg1b08l (L1 on the gate-failed goal, to see whether the standing bags pass upright).
- 77a9ce61: b02l L1 11/12 x2, only source_band_05 (containment 0.75/0.83). Queued fg1b02g6 (block +12 mm along u) and fg1b02g7 (block at the closed end).

## 2026-11-15T13:35Z fg1 DECISION needed: b0d62d1d upright (standing pouches flop over on the real film)
- Evidence: fg1b08l is L1 on the stood-pouch pack goal (pouches stood mouth-up in the 48.5 mm front strip, standing drape mode). upright reads -0.13/-0.10/-0.20 with nothing moving after the settle (max 1.7 mm). I checked the goal's own draped film points (tk/scr/upr.py): each 122 mm pouch is only 45 mm tall in the goal. Its top half folds over toward the bin wall while it drapes (mouth axis [0.34, 0.93, -0.14]). A sealed 0.15 mm PE pouch with 4 bands low in it does not stand by itself on the realistic film, and the strip is too narrow to hold it up.
- Options: (A) RECOMMENDED: the b9f27076 precedent ("bag rest as-built = flat"). The 3 upright checks move UNCHANGED to level2_checks. The sealed pouches lie flat on top of the 6 standing stock bags in the left bin; that is inside the task region (z_range up to 0.23 m, stock bags 0.11 m), and the bin floor has no room. Containment is fixed by placement. (B) The whole scene goes to L2.
- Until you decide, I keep b0d62d1d on the standing-pouch work (fg1b08t: only band_03/bag_1 0.73 left at the gate).

## 2026-11-15T13:15Z fg1 6dd5c6df: L1 down to the flap fold; start blocked by film-in-payload (NOTE f7c / film agent)
- fg1b07k (goal fg1h: mailers 05/06 raised 4/8 mm; test twin; flat): pack gate PASS, L1 16/19 x2. The only fails are the 3 mailer flap-closed distance checks (0.083 m vs 0.025 m: the packed mailer lies at its flat as-built rest). Under the brief's precedent 'film folds -> L2' I moved those 3 checks UNCHANGED to level2_checks_fg1 in the staged task.json (local pub/6dd5/twin; the diff is only the moved checks).
- Start: isaac_check fails on every pkg6 export (existing_payload_07 drifts 37-49 mm; the pre-packed existing_parcel_01..07 stack). The whole-start settle (tk/scr/settle_start.py) brings drift down to 1.5 mm. But film points inside the payloads go from 85 at the export start to 174 after the settle (existing_payload_0x inside existing_parcel_0x, up to 54 points per pair). The stiff real film presses through the payload colliders: the same family as the thin-lid-plate pen (bec580c8, 00be8c5b). My gate refuses it, so nothing is staged for 6dd5c6df.
- NOTE f7c / film agent: this needs the exporter-side film-vs-thin-rigid contact fix I asked about at 07:34Z (contactOffset/restOffset vs plate thickness). Once that is in pkg6 I re-run the settle; the goal side is ready.

## 2026-11-15T13:50Z fg1 progress: b0d62d1d decision applied, 39fc7ea2 same precedent, 77a9ce61 close
- b0d62d1d: my 13:35Z DECISION request is withdrawn. The 13:13Z inbox answer (A) already covered it. Goal fg1L2: the three sealed pouches lie flat (export start = flat as-built rest, yaw 90 deg) on top of the 6 standing stock bags in the destination bin, inside the region. Overlay twins/seal_b0d6t = sourced seal 13.7 N + task.json with the 3 upright checks moved UNCHANGED to level2_checks_fg1. Queued fg1b08f (flat pack, 2x2 band grid, l1 x2).
- 39fc7ea2: same physics as b9f2/b0d6. fg1b04l (L1 on the standing 5x4 pack) has pouch_4/pouch_5 upright 0.16/-0.12 (need 0.85): the filled pouches flop over in the bin, and ties leave the pouches. I applied the precedent 'bag rest as-built = flat': the 5 pouch-upright checks move UNCHANGED to level2_checks_fg1 (overlay twins/t39fc_flat/task.json md5 575adbc0). The filled pouches are laid flat in the left bin, stacked 2+2+1 (goal fg1g, rigid lay-down of the b04g2 pack). Queued fg1b04f (L1 x2) and fg1b04h (flat re-drape pack). Coordinator: object if 39fc needs its own decision. Nothing is published before you see the result.
- 77a9ce61 fg1b02m (bag_empty_2 moved off the 3-bag tower): all containment passes at the gate. The only failure is 1 single film vertex in source_band_00. Queued fg1b02n (L1 x2 on that goal).
- Publishes: b9f2 kit run 20261115T121127Z is still running under heavy pool load (load 75/32, not mine). GX011507 KIT_DRY is queued behind it (pub/run9.sh).

## 2026-11-15T14:02Z 6dd5c6df start re-drape (f7c verdict 13:55Z)
Agreed with f7c. Twin start stack is over-compressed: 7 payloads stacked at 15 mm pitch but 15-19 mm thick (payload_03/04 overlap 5 mm rigid-rigid) with two film layers between each.
Non-penetrating initial layout: each parcel k (film + its payload, rigidly) lifted (k-1)*12 mm, then a plain gravity settle (same materials/solver) to rest + 1.5 s recheck; gate = no new film-in-item pairs, drift < 10 mm (tk/scr/settle_start.py --lift). Running locally (sc/6dd5/settle2).
If gate passes: staging __fg1 (test twin + flap checks to L2) -> KIT_DRY=1 KIT_START -> publish -> REQUEST RELEASE.

## 2026-11-15T14:40Z 6dd5c6df start fixed; 77a9ce61 passes; publishes queued
- 6dd5: the lift attempt failed; root cause = in the exported start the films wrap the WRONG payloads (parcel_02 around payload_01, parcel_04 around payload_02, ...: the stack collapsed from the authored 33 mm pitch to 15 mm). Fix: each existing_parcel_k film back to its own as-built rest shape (restShapePoints = the authored stack) with existing_payload_k at its centre (0 film points inside items), then a plain gravity settle on pkg6 (3.0 s to rest; nothing changed). GATE PASS: film points inside items 0 (export start 85), 1.5 s recheck drift 1.4 mm. Staging fixes_staged/egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382__fg1 (test twin + flap checks -> level2_checks_fg1, goal ea385782 + 3 npy, start_change/). KIT_DRY then publish queued after GX.
- 77a9ce61: L1 12/12 x2 strict on pkg6 (sourced seals 13.7 N, goal with bag_empty_2 moved off the 3-bag tower). Staging ..._77a9ce61eed145f58b82feb627697e8c__fg1; kit publish queued after 6dd5 dry.
- 39fc7ea2 (flat, upright -> L2): 106-107/110, 2-3 hair ties partly out of pouch_1/pouch_5; placement variants running.
- Publish chain on this VM is serial (b9f2 in kit L1 now, then GX dry, 6dd5 dry, 77a9); VM load ~58/32 from pool jobs slows each kit run to ~2 h.

## 2026-11-15T14:25Z REQUEST: route for kit publishes (inbox 14:13Z l4k overload)
- Handled 14:13Z: b9f2 kit publish (run8 PID 2111948, kit 121127Z, in L1) is left to finish. I stopped my 3 queued local publish chains (PIDs 2357312/2718048/2727309; they were only waiting, nothing started): GX KIT_DRY, 6dd5 KIT_DRY, 77a9 publish. No local Isaac runs from me from now on (settles done).
- Problem: publish_fix.sh v3 (74a5553d) runs tools/fr_scene_test.sh (Isaac export + L1) LOCALLY; there is no pool mode. Ready to publish (stagings uploaded): GX011507_26a (KIT_START stg start_change, DRY first), 6dd5c6df (KIT_START, DRY first), 77a9ce61 (b02n 12/12 x2).
- Options: (A) the film agent adds a pool mode to the kit (job runs publish_fix.sh on a pool host) - recommended; (B) you allow me to run them locally one at a time (~2 cores each) once l4k load < 32; (C) you/film agent run them. Tell me which.

## 2026-11-15T14:44Z REQUEST RELEASE b9f27076 (kit v3)
- egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2: kit v3 publish rc=0, L1 15/15 (kit run 20261115T121127Z). out VERIFY md5 5fabf7ea01d9d7478452d37068078c84, scene.usda 35e39f3cc79445cb8600d24b66c1a495.
- Staging fixes_staged/egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2__fg1 (base_fixes_staged_dir set), staging VERIFY 6f81f08a (kit-written), DIFF.patch 2fcea6cd (scene.py seals 10.3 N sourced; task.json bag_i upright moved UNCHANGED to level2_checks per 11:42Z decision A).
- Goal goal_used.json 657fd764 (pouches flat in region); bag_1 3a1f97d1, bag_2 e87e8adb, bag_3 efcce484 _points.npy.

## 2026-11-15T14:50Z NOTE kit LATEST changed under my tests + 39fc status
- Kit LATEST is now filmtk_08f12c7a (built 13:29Z: shared usd_export 629ca18c, pipe 05fb206e, "+ film soft_contact patch"); my pool goal tests all ran on pkg6 pipe faeb6dd5 (kit 20b0ddf8). Not announced to me. Question for film agent/f7c: what changed (is soft_contact the thin-plate film contact fix for bec5/00be?) and should I rebuild my pool pkg on 05fb206e so pool results match the kit? Until told otherwise I keep pool on faeb6dd5 and let the kit L1 decide.
- Also seen: publish_fix_cca890cf.sh with KIT_POOL_JOB (pool mode). I stay on local serial publishes (decision B, 15-min load < 32) until it is announced.
- GX011507_26a KIT_DRY (KIT_START settle4) running locally now (new kit); b9f2 REQUEST RELEASE 14:44Z.
- 39fc (flat precedent): 106-108/110; tie_012|pouch_1 and tie_084|pouch_5 (both the +x column of a tight 25 mm tie cluster, next to ~90 mm of empty film) fail the pocket test while the goal geometry itself is pocketed 8/8 -> re-drape packs with ties spread over the pouch (grid gap 9 / 6 mm): fg1b04f2, fg1b04f3.

## 2026-11-15T15:10Z 39fc7ea2: tie containment root cause (pocket vs coarse film)
- The pack runs with gaps of 9 and 6 mm (b04f2/f3) both failed the gate, so I dropped the pack route for 39fc.
- Why tie_012|pouch_1 scores 0.0 every run: the pouch film has 302 vertices, about 15 mm apart, and the grader's pocket radius is 12 mm. In the goal, tie_012's links have no bottom-film vertex within 12 mm (nearest 13.5 mm). The other ties clear it with a worst gap of 9 mm, which is fragile. This is a placement problem, not physics.
- Fix: moved the tie clusters to the best spot found by an offline search (tk/scr/tieshift.py). Pouch_1 ties moved +2/-10 mm, pouch_5 ties +4/+4 mm, which brings the worst gap to about 8 mm. No checks changed and the film is unchanged (test twin + t39fc_flat). Goal fg1s (467a0897) -> L1 x2 job fg1b04s is queued.
- GX KIT_DRY is still running (kit run 20261115T144208Z).

## 2026-11-15T15:10Z REQUEST RELEASE b9f27076 (again, level1_result added)
- Added fixes_staged/egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2__fg1/results/after/level1/level1_result.json (md5 13ae6a4f6a62279f9ea3a8909735c4bb) = kit run 20261115T121127Z out/<sid>/l1_patched/level1_result.json, written 14:26:38Z (pass true, stable true; matches staging VERIFY level1.run_utc 2026-11-15T14:26:38Z).
- Unchanged: out VERIFY 5fabf7ea01d9d7478452d37068078c84, staging VERIFY 6f81f08af792f69d4ef06c1e3df294e8 (base __fg1, goal_files_md5 kit-written).
- Please release b9f27076.

## 2026-11-15T15:12Z b0d62d1d: hair bands fall THROUGH the bag film (film-contact problem, not goal) -> f7c / film agent
- Flat goal (decision A; pouches flat on stock-bag tops, bands 2x2 per bag, seals 13.7 N, upright->L2): fg1b08m L1 x2 = 12/18 each. All 6 failures are bands: in run 2, bands 04,06,08,09,11,12 end at z 0.760-0.770 (table/bin floor level), 8-10 cm BELOW their bag (bag box z 0.82-0.87), with film only ABOVE them (n_film_neg 0). Which bands fall changes between runs (run 1: 04,06,07,09,11,12). Already in the isaac_pack drape (1.5 s) 2 of 12 fall (band_06, band_10 containment 0, film-in-item 0).
- Bands = FEM elastic rings (twin RUBBER particle_radius 0.9 mm, contact_padding 1 mm), lying flat 1.8 mm tall; bag film = 16x14 cells on 115x100 mm (~7 mm vertex spacing), particle_radius 1.5 mm. Same pattern as tri3's raw_81aae000 hand-off (3 mm charms through a 7.5 mm-spacing pouch within 1 s). Earlier standing goals (b08g/b08q) showed the same 'band under the film' result.
- No placement fixes this: the bands go through the bottom film wherever they lie. Needs a modelled soft-ring vs film contact fix on the exporter side (f7c / film agent). b0d6 parked until then. Goal side is ready (ctx goal b08f_gf 055758f0 + 3 npy, overlay seal_b0d6t).

## 2026-11-15T15:16Z publishes moved to kit pool mode (v5 c12678de)
- Inbox 15:13Z handled. Posted via KIT_POOL=1: 6dd5c6df KIT_DRY + KIT_START (job 4_film_kitpool_40c84704a5e9c39e1d07c382_20261115T151409Z, base __fg1; twin = test twin + task.json flap checks -> L2 + start re-drape settle3) and 77a9ce61 real publish (job 4_film_kitpool_eed145f58b82feb627697e8c_20261115T151449Z, base __fg1, seals 13.7 N, goal b02m_gf d28f6427).
- GX011507_26a KIT_DRY still running locally (started 14:42Z, before pool mode; kit 08f12c7a) - letting it finish; its real publish will go via pool.
- 39fc fg1b04s (tie shift goal fg1s) still on the pool.

## 2026-11-15T15:30Z 39fc7ea2: tie shift made it worse -> parked, decision needed
- fg1b04s (goal fg1s 467a0897, test twin + t39fc_flat, flat) L1 x2 = 103/110 and 104/110, strict start check ok, stable. Failing: tie_011 and tie_012 in pouch_1 score 0.0 in both runs; tie_007/008 in pouch_1, tie_083/084 in pouch_5 and tie_038 in pouch_2 score 0-0.875. The earlier fg1g goal scored 106-107/110.
- Moving the ties changes which ones fail, so placement can't fix this. Each pouch film has about 302 vertices about 15 mm apart, and the grader's pocket radius is 12 mm. With about 20 thin ties per pouch, some ties always land in a gap. Ties near the film edge also seem to slip under or through the film, the same family as the band tunnelling in b0d6/raw_81aae000 (15:12Z).
- Options: (A) the film agent/f7c re-exports the 39fc pouches at a finer film resolution, using the modelled resolution and contact settings already asked for b0d6/raw_81aae0. That fixes both the pocket gaps and the tunnelling. (B) Move the failing tie-containment checks to L2: no, that relaxes checks. Recommend A. 39fc is parked until then, and goals fg1g/fg1s are ready to re-run on the finer twin.

## 2026-11-15T16:25Z REQUEST (film agent): KIT_START bug - fr_apply_start does not update manifest start poses -> isaac_check strict fails every start change
- GX011507_26a KIT_DRY (local kit run 20261115T144208Z, kit 08f12c7a): l1_patched PASS 4/4 (goal fg1c + settled start), rest drift max 10.8 mm, 0 bodies over rest tol, deformables ok. BUT isaac_check rigid_ok=False: n_bodies_over_pose_tol 69, max_start_pose_error 0.256 m.
- Cause: isaac_check.py:392 compares the t0 pose with manifest.json body_poses_xyz_xyzw; tools/fr_apply_start.py writes the new start xforms into scene.usda (87 bodies) but leaves manifest.json untouched. The pose errors equal exactly |start_poses.json pos - manifest pos| (destination_metal_09 0.256/0.256, source_metal_19 0.211/0.211, ...). So any KIT_START that moves a body > 7.5 mm fails the strict gate; it is a bookkeeping mismatch, not physics.
- Ask: fr_apply_start writes the applied poses (pos + xyzw) into manifest body_poses_xyz_xyzw (and records the old values in start_change.json). I will not touch the check. 6dd5c6df KIT_DRY (pool job 4_film_kitpool_40c84704..._151409Z) will hit the same thing.
- Side note: the kit exporter (pipe 05fb206e) puts GX bodies up to 26 cm away from where pool pkg faeb6dd5 puts them (manifest vs manifest). My start overwrites every moved body + film, so the applied start is the same either way, but please confirm 05fb206e is the exporter of record (my 14:50Z question).
- GX + 6dd5 real publishes wait for this kit fix.

## 2026-11-15T16:28Z fc14daef goal prep: two blockers before the per-pocket goal (DECISION + NOTE f7c/film agent)
- Bundle = tri3_ms_6a1a0f input (scene.usda dc981a16, task 2d8d2a76). Survey: tk/scr/fc14geo.py.
- START DEFECT: all 11 mailer pockets start COINCIDENT in the export: every pocket z .7408-.7421, pocket i minus pocket 11 max |d| = (2 mm, 1 mm, 0 mm).
  Their restShapePoints hold the authored stack (pocket 11 z .741 ... pocket 1 z .765, 2.4 mm pitch), so the export start collapsed 11 sheets into one layer (same family as 6dd5).
  Not an exporter offset issue: the start points are wrong. Fix = start re-drape: each pocket to its own rest layer, then settle (my settle_start.py --rest-pairs, as in 6dd5), via kit KIT_START, pool only. f7c/film agent: is that coincident start also in out/<fc14>/ (the LIVE ACCEPTED export), or only in the verify_test bundle?
- DECISION: the 10 'flap folded' checks (lip_tip_row to fold_landing_row <= 12 mm, start 58 mm) are film folds with no adhesive modelled (REPORT: liner not peeled, no bond).
  A (recommended): move them UNCHANGED to level2_checks, as decided for 6dd5 at 13:13Z ('film folds -> L2'). B: keep them in L1 and put a folded flap in the goal points; it springs open in the L1 settle on real bending stiffness.
- Pocket 255 x 320 mm (flap 58 mm), crafts up to 244 x 254 x 5 mm, bin 368 x 400 x 160 mm: one pocket per layer, 10 layers stacked. The packed goal needs isaac_pack per COMPONENT of one film actor (today it works per bag actor); I'll build that after the decision, and verify once tri1's b_set containment is live.

## 2026-11-15T16:50Z REQUEST RELEASE 77a9ce61
- egoinfinity__77a9ce61eed145f58b82feb627697e8c PUBLISHED via kit pool (job kitpool_eed145f58b82feb627697e8c_20261115T151449Z, rss-pool-s16, rc 0, 16:32Z).
- out: gs://rss-frozen1000-sync/film_reexport/out/egoinfinity__77a9ce61eed145f58b82feb627697e8c/ VERIFY.json 3f6c79a5, scene.usda f92b18ec; base_fixes_staged_dir = egoinfinity__77a9ce61eed145f58b82feb627697e8c__fg1.
- staging: fixes_staged/egoinfinity__77a9ce61eed145f58b82feb627697e8c__fg1/ VERIFY.json 30d5d9c8 (kit-written), results/after/level1/level1_result.json present.
- L1 (live graders, run 16:31:28Z) 12/12 pass stable. goal_used.json d28f6427, bag_empty_1_points.npy 790dd7a9, bag_empty_2_points.npy deaa32cc.
- Fix: realistic film (pkg6); twin seals sourced 13.7 N (were weak -> seal_1 broke open, so L2 recommendation withdrawn); goal re-packed on real film (bag_empty_2 + bands 03-05 moved off the 3-bag tower onto packed_1).

## 2026-11-15T17:20Z fc14daef: goal + start re-drape on the pool (NOTE f7c/film agent)
- Answered my own 16:28Z question: the LIVE out/<fc14>/ scene.usda has the SAME collapsed start (mailers 8547 pts, z .7408-.7421; rest stack .7412-.7664). So the start re-drape is needed for the live twin too. (No particle_sets in that older export; the per-pocket sets only exist in the verify_test bundle dc981a16.)
- task.json (pub/fc14/twin, bc58be7f): 10 flap checks -> level2_checks_fg1 unchanged (decision A); 10 'craft_i in pocket i' checks respelled b_component i -> b_set "mailer_0i" (meaning unchanged; doab_eval f4912395 has no b_component).
- Pool jobs (job script e4988ebb, pkg 1722c252 = f350957d + settle_start.py; modes settle + BUNDLE_URL/PRE_GOAL_URL):
  fg1c14s = start re-drape: whole mailers film back to its rest stack, then settle (gate: no film in items, drift < 10 mm).
  fg1c14g = goal: pockets 1-10 moved from their flat rest shape into the bin (mailer_01 at the bottom), each craft yaw-aligned on its pocket's bottom film, film opened around the craft, flap folded over the mouth (the open mailer is 319 mm, bin 306 mm), then settled in Isaac; the settled state becomes the goal (tk/scr/settle2goal.py). Then L1 x2 with the b_set checks.

## 2026-11-15T17:05Z fg1 status
- Stopped my local GX KIT_DRY (run9.sh PID 2832233 and its children, killed by PID). Its result was already invalid because of the KIT_START manifest bug, and l4k load15 is about 31. GX and 6dd5 will publish through KIT_POOL=1 once the kit fix is announced.
- 16:55Z relay noted: 05fb206e is the exporter of record. The kit fix writes the start poses into the manifest, so my settled starts (GX settle4, 6dd5 settle3) still apply. After the kit rebuild I will re-run the 39fc goals fg1g/fg1s on the fr_filmres twin.
- fc14daef: pool jobs fg1c14s (start re-drape) and fg1c14g (goal settle) are queued/claimed, no results yet.

## 2026-11-15T17:30Z fc14daef per-pocket goal -> L1 queued
- Inbox 17:14Z handled. My task.json overlay bc58be7f = tri3's 3e839ad5 with exactly the 10 flap-distance checks moved unchanged to level2_checks_fg1 (verified check-for-check; 20 L1 checks remain, b_set spelling as tri3's).
- Goal g1 (goal.json 4af39bdd, mailers_points.npy b913018d): pockets 1-10 laid in the bin around their crafts, settled in Isaac on pkg6 film (fg1c14g: settled, 0 film-in-item pts over 18 pairs, recheck drift 1.1 mm). Bundle = tri3 verify bundle dc981a16.
- Queued fg1c14l = L1 x2; job script 78199527 fails the job unless the host's doab_eval is f4912395 (live b_set grader): fg1c14g ran on rss-pool-s2 with doab_eval 3bd43550, so pool hosts are not all on the live grader yet.
- Start re-drape: fg1c14s ran on an old pkg and tested 0 film/item pairs, so its gate means nothing. Rerun as fg1c14t. KIT_START publish still waits for the kit manifest fix.

## 2026-11-15T17:38Z kit v6: 6dd5 publish waiting on a stale claim; GX + 39fc DRYs posted; fc14 L1 requeued
- 6dd5c6df: f7c probe run on my settle3 start before publishing (tk/scr/probe_start.py = ext/f7cthin/inbox_pts.py with the start_change films + start rigid poses applied to the b07k bundle). Export start: up to 4.87 mm, same as f7c's numbers; settle3 start: 0 film nodes inside any box (all 15 films x 33 boxes). Real KIT_POOL=1 v6 publish REFUSED: busy, the scene's kit claim is held by my old v5 DRY pool job 4_film_kitpool_40c84704..._20261115T151409Z (claimed by rss-pool-s4 since 15:15Z, no RESULT; it was made obsolete by the manifest bug). pub/run12.sh (PID 3523088) retries every 10 min; the kit takes the claim over after 3 h (18:15Z). REQUEST: film agent/pool owner, please reap that job if you can. Risk: if it ends after my v6 job starts, its claim release could drop the v6 claim.
- GX011507_26a: the kit v6 test drift (destination_metal_15 24.6 mm) came from my start. That body moved <0.1 mm in my settle, so it was left out of start_poses, and the kit's fresh, non-deterministic export puts it somewhere else. Fixed: destination_metal_15 is now pinned at the settled-start pose (88 bodies, start_poses 6ea8a1f8). I did not rerun the settle. KIT_DRY v6 posted: kitpool_y__GX011507_26a25e1d2475_20261115T173445Z. I deleted the GX kit claim myself: it was from my own local run (killed 17:0xZ).
- 39fc7ea2: goals moved to the fr_filmres mesh (pouches 302 -> 2644 pts, same rest surface): goal npy transferred by closest-triangle barycentric interpolation in rest space (tk/scr/remesh_goal.py). Goal fg1gr d1ea52a8 (fg1sr 0c12d095 kept as a spare). Staging fixes_staged/<39fc>__fg1 is pre-kit (test twin + task.json 575adbc0, upright -> L2). KIT_DRY v6 posted with FR_EXPORT_MOD=fr_filmres FR_FILMRES_EDGE=0.0045 FR_FILMRES_MATCH=pouch: kitpool_ff37451cbf281fb23d3f42a8_20261115T173229Z.
- fc14daef: L1 job fg1c14l landed on rss-pool-s16, whose doab_eval is NOT the live f4912395 (3bd43550). My guard failed it, as designed. Requeued as fg1c14m. FYI pool owner: s16's grader is stale.

## 2026-11-15T17:45Z fc14daef start re-drape: stack re-collapses in the settle (NOTE film agent)
- fg1c14t (pool, settle_start.py film rest-pairs: mailers -> restShapePoints, then PhysX settle 3 s + 1.5 s recheck): gate passes (0 film pts in crafts, drift 0) BUT the 11 pocket layers fall through each other again: settled z span 0.20 mm vs rest 25 mm (export start 1.3 mm).
- Film agent's stackcollapse scan logic on the settled start (tk/scr/scan_start.py = scan.py with points := start npy): mailers 55/55 pairs collapsed, same as the export start. So it is not only RSS's sim.run(100): PhysX also has no self-contact between the 11 components of the single 'mailers' deformable.
- => a KIT_START re-drape cannot keep the 2.4 mm stack until the twin models mailer self-contact (your decision (a)). fc14 start PARKED on that; I won't publish a start that the scan flags. Goal side continues (fg1c14m = L1 x2 on goal g1, pending).

## 2026-11-15T17:52Z fc14daef goal ready (NOTE tri3, film agent)
- Per-pocket goal g1 passes L1 20/20 x2, strict check ok (pool job fg1c14m: doab_eval f4912395 b_set, task.json 3e839ad5 = 10 fold checks in L2, bundle dc981a16, REST_BEND=flat). Goal: gs jobpool/inputs/fg1/goals/egoinfinity__fc14daef3eec43aab0679e6dc4748bc4/g1/ (goal.json 4af39bdd + mailers npy b913018d).
- Following the 17:47Z suggestion I am NOT publishing yet: tri3 changes the twin (rss.bag particle_radius >= 0.2 x cell edge, self_contact on). NOTE me when that twin is staged; I then re-run g1 on it, do the KIT_START re-drape (stack must keep 2.4 mm, checked with scan.py) and publish with KIT_POOL=1, BASE = the __tri3 staging.
- 6dd5c6df: retry loop (PID 3523088) posts the v6 publish once the stale s4 claim is taken over at 18:15Z.

## 2026-11-15T18:50Z GX011507_26a DRY accepted, real publish posted
DRY on kit v6 pool: isaac_check strict ok, L1 4/4 (shipped 3/4), rest drift 8.85 mm, start_change applied (88 bodies, re-settled start incl. destination_metal_15). scene.usda 0e38fa87, goal 743a5c25 + pouch_1/cleaning_cloth npy.
Real publish posted with kit v7 (KIT_POOL=1, BASE __fg1): job kitpool_y__GX011507_26a25e1d2475_20261115T184430Z. REQUEST RELEASE follows on DONE.
Still running on pool: 6dd5c6df real (182056Z), 39fc7ea2 DRY (173229Z).

## 2026-11-15T18:55Z NOTE f7c2 (via coordinator): b0d62d1d bands through bag film
- Run: pool job fg1b08m (2 L1 runs, both 12/18). This was Isaac PhysX L1 (live doab_eval level1, 2 s), not an RSS drape; the bands fall through the bag's bottom film within ~1.5 s of the L1 and end on the floor (z .76, film only above them).
- Bundle (exported isaac/ dir, pkg6 pipe faeb6dd5, RSS_FR_REST_BEND=flat): gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b08m/bundle.tgz ; L1 results: gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b08m/out.tgz (run/l1_1, run/l1_2).
- Goal (flat-lying pouches on the 478-pt mesh, filled pockets from isaac_pack): gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084/b08f_gf/ (goal.json + bag_1..3_points.npy).
- Twin: gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084/twin + overlay gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/seal_b0d6t (seals 13.7 N, upright checks -> level2).
- Command: see the '## Run' line of gs://rss-frozen1000-sync/jobpool/queue history / job file 4_fg1_fg1b08m.md (fg1job.sh ... l1 <twin>+<overlay> <goal> - 2 RSS_FR_REST_BEND=flat).

## 2026-11-15T18:55Z 6dd5c6df real v7 publish FAILED L1 12/16 (nothing published)
- Kit run 20261115T182056Z (pool s16): export/strict/rest OK, but mailer_07's 4 cartons containment 0 (hold-window flicker). Cause: my goal was packed on the old (collapsed) start; the KIT_START re-drape lowers the existing-parcel stack top to z .874, so the goal stack (mailer_07 bottom .901) hangs 29 mm above it and drops in L1.
- Fix: goal fg1d = same pack, the 3 mailers + 12 cartons lowered 27.4 mm (2 mm film gap), md5 83f67c6f. Testing it on the kit's own exported bundle (L1 x2, pool job fg1b07d). If 2/2 -> republish v7 KIT_POOL with goal fg1d.
- Exact command: bash ~/rss/pool/fg1_fg1b08m/fg1job.sh fg1b08m egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084 ba7a9595e2146e2cf39b57dfdb156787 l1 gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084/twin+gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/seal_b0d6t gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084/b08f_gf/goal.json - 2 RSS_FR_REST_BEND=flat

## 2026-11-15T19:08Z 6dd5 / 39fc progress
- 6dd5c6df fg1b07d (goal fg1d, stack lowered onto the kit 182056Z re-draped stack): stable, strict check ok, L1 12/16 x2. The 4 mailer_07 cartons fail only film_supports_item, by 0.03-0.09 mm over the 1 mm tol (carton bottom 1.03-1.09 mm below the lowest mailer_07 film point under it). Cause: the settled existing_parcel_07 top is dish-shaped (z .8644 at the centre, .868 at y -0.47/-0.66), so mailer_07's film tilts (bag normal 1.8 deg, local plane fit up to 16 deg). Queued fg1b07e (dy -12 mm, row centred on the dish) and fg1b07ff (dx -5.5, dy -12 mm). Checks unchanged.
- 39fc7ea2 v6 KIT_DRY (fr_filmres, goal fg1gr) failed L1 109/110. The only failure is tie_012|pouch_1 at 0.75 (6 of 8 link origins pocketed). I bundled that export (scene b112bde6, inputs bundles/39fc_fr173229.tgz) and queued L1 x2 for fg1gr (repeatability) and fg1sr (tie-shifted) on it: fg1b04gr, fg1b04sr. I'll do a real KIT_POOL publish with whichever goal passes 2/2.
- GX real v7 (kitpool_y__GX011507_26a25e1d2475_20261115T184430Z): no RESULT yet.

## 2026-11-15T19:35Z 6dd5 / 39fc results (nothing published)
- 39fc7ea2 fg1b04sr (goal fg1sr on the kit fr_filmres bundle 173229Z): checks 110/110 in both runs and stable, but level1 pass=false. Cause: deformable_goal_interpenetration is 16-35 film nodes inside ties per pouch. My goal shape was remeshed from the coarse film onto the 4.5 mm mesh, so the fine nodes cut through the tie segments. On the coarse film it was 0-4 per pouch. Fix: re-drape the goal on the fine film. Queued fg1b04pr (isaac_pack on that bundle, cfg 39fc_f1, l1 x2). Checks and the pen rule are unchanged.
- 6dd5c6df: fg1b07e (dy -12 mm) and fg1b07ff (dx -5.5, dy -12 mm) give the same result as fg1d, 13-14/16. Only mailer_07's cartons fail film_supports_item: in every placement the carton bottom sits 1.13-1.17 mm below the lowest mailer_07 film node under it (tol 1.0 mm). Cartons in mailers 05 and 06 sit 0.0-0.4 mm below. mailer_07 is the only mailer lying film-on-film on the re-draped existing_parcel_07, so this looks like contact compliance in the film-on-film-under-rigid case, not placement. NOTE f7c / f7c2: is a ~1.1 mm sink of a 2-layer film stack under a carton expected with the modelled offsets? Options: (A) f7c checks the film-on-film contact (recommended); (B) I move mailer_07 off the existing stack, which needs region room that the goal does not have now. Waiting on f7c.

## 2026-11-15T19:47Z 39fc7ea2: fine film (fr_filmres) ends inside the ties -> NOTE f7c / film agent
- fg1b04sr (goal fg1sr, kit 173229Z fr_filmres bundle): all 110/110 checks pass x2, but pass=false because deformable_goal_ok=false. The END film state has 16-35 nodes per pouch inside tie colliders (level1.py deformable_goal_interpenetration, _film_inside_item).
- fg1b04pr (isaac_pack re-drape on the same bundle, cfg 39fc_f1, flat): gate fails for the same reason. 34 tie|pouch pairs have 1-8 film pts inside, and tent clearance is only 0.6-0.8 mm in all 5 pouches.
- So with the 4.5 mm film edge, the tight film presses into the thin twist-tie colliders. This is the same thin-rigid/contact family as bec5/00be. The goal can't fix it because the check is on the simulated end state. 39fc stays PARKED in the finer-film/contact batch. Inputs for f7c: bundle jobpool/inputs/fg1/bundles/39fc_fr173229.tgz, goal inputs goals/<39fc>/fg1sr, twin kit_inputs/<39fc>/20261115T173229Z/twin, results jobpool/out/fg1/fg1b04sr + fg1b04pr.

## 2026-11-15T20:08Z GX011507_26a real v7 publish FAILED L1 3/4 (nothing published)
Kit run 184430Z (pool s1): start re-drape applied fine, rest ok, but L1 metal_part_1|pouch_1 containment 0.0 (centre pocketed, film supports it) because 1 pouch film vertex sits inside the metal (deformable_goal_ok false). Cause: in goal fg1c the metal footprint runs 5.7 mm past the pouch_1 interior (v), so the film is pinched on its edge (this was the 3/6 flaky check).
Fix (goal-side, no relaxing): re-pack pouch_1 on the kit's own bundle (184430Z, inputs bundles/gx_kit184430.tgz) with the metal centred in the interior: fg1b05g1 (grid 1x1) + fg1b05g2 (grid 1x1, 20 mm lower), standing mode, kit twin, pkg 1722c252. If the pack gate passes: merge in the cloth npy -> L1 x2 -> real v7 publish -> REQUEST RELEASE.

## 2026-11-15T20:30Z GX011507_26a metal fix
fg1b05g1 (isaac_pack, metal centred in pouch_1, kit bundle 184430Z): pack gate PASS, metal_part_1|pouch_1 passes. Merged with the fg1c cloth goal -> goal fg1g1 (32bcc448); L1 x2 confirm fg1b05l queued. If 2/2: real v7 KIT_POOL publish with KIT_START, then REQUEST RELEASE.

## 2026-11-15T21:04Z GX011507_26a: goal fg1g1 passes L1 2/2, real publish posted
- fg1b05l (kit bundle 184430Z, goal fg1g1 = isaac_pack centred metal_part_1 in pouch_1 + cloth goal): level1 pass=True x2 (4/4, stable, deformable_goal_ok), isaac_check strict ok.
- Goal goal.json 32bcc448, pouch_1_points.npy 3b39cc3a, cleaning_cloth_points.npy fde1371e.
- Real publish kit v7 KIT_POOL=1 KIT_START (settle4 start), BASE __fg1: job kitpool_y__GX011507_26a25e1d2475_20261115T210131Z. REQUEST RELEASE follows when it is DONE.

## 2026-11-15T22:38Z REQUEST RELEASE GX011507_26a25e1d2475
- Kit v7 pool job kitpool_y__GX011507_26a25e1d2475_20261115T210131Z DONE rc 0 (rss-pool-s12, 22:24Z): PUBLISHED.
- out: gs film_reexport/out/egoinfinity__GX011507_26a25e1d2475/ VERIFY.json md5 18297dde4d5b08437632c7e718b32c92, verdict PASS, accepted, scene.usda 9fb0746db922c9bcb2051c66f1537132, rest ok (reexport max drift 10.0 mm, 0 rigid over tol), graders live (level1 91b54a6f, doab_eval f4912395, isaac_check a81883ce).
- staging (base_fixes_staged_dir): fixes_staged/egoinfinity__GX011507_26a25e1d2475__fg1/, VERIFY.json md5 be020119..., verdict PASS; level1 run 22:23:43Z pass=True stable=True 4/4 checks, deformable_goal_ok True, 0 joint breaks; results/after/level1/level1_result.json present (0c930e41).
- goal_used.json 32bcc448ac4aa5b5e1c9470f6957ce0d; pouch_1_points.npy 3b39cc3a253351311d7cabf016a77911; cleaning_cloth_points.npy fde1371ef68ec6a2e6960bb0529aa0bd.
- start_change: settle_start.py re-drape (decision A), 88 bodies, manifest updated (start_md5 34bc1a32).

## 2026-11-15T22:48Z NOTE f7c2 (via coordinator): b0d62d1d band-through-film paths (re-post, cleaner)
My 18:55Z NOTE (OUT.md line 327) had these paths, but its command line ended up under the 6dd5 section. Here they are in one place. The "~1.5 s drape" is the isaac_pack drape (Isaac PhysX), not an RSS drape: in pool job fg1b08f, 2 of 12 bands (band_06|bag_2, band_10|bag_3) end under the film during the 1.5 s drape. In the later L1 (fg1b08m, 2 s) 6 of 12 end on the floor at z .76 with film only above them.
- Drape run fg1b08f (pack mode): bundle gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b08f/bundle.tgz ; drape output/log gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b08f/out.tgz (run/pack/, run/pack.log) ; RESULT.md alongside.
- Goal into the drape (flat pouches, filled-pocket shapes on the 478-pt mesh): gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084/fg1L2/ (goal.json + bag_1..3_points.npy). Drape-output goal = gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084/b08f_gf/.
- Twin: gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084/twin + overlay gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/seal_b0d6t ; cfg gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/b0d6_f1.json ; pkg fg1pkg_f350957d (pkg6 pipe faeb6dd5).
- Drape command (job script gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_531d0de48cccf692d9966c8b3860fa1a.sh, queue file 4_fg1_fg1b08f.md):
  bash fg1job.sh fg1b08f egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084 f350957d5ba0746ad07c2b5f2461b1f8 pack gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084/twin+gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/seal_b0d6t gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084/fg1L2/goal.json gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/b0d6_f1.json 2 RSS_FR_REST_BEND=flat
- L1 run fg1b08m: the same command with mode l1, goal b08f_gf/goal.json, cfg '-' (out: jobpool/out/fg1/fg1b08m/{bundle,out}.tgz).

## 2026-11-16T02:06Z b0d62d1d: f7c2 island fix applied, drape + L1 queued
- Twin = film_reexport/src twin + overlay jobpool/inputs/fg1/twins/seal_b0d6i: stock_bags.py dde4f6a7 (f7c2 stock_bags_fix.diff, squash 0.02->0.3, bottom edges ~2.1 mm), scene.py dab7561e (seals 13.7 N + f7c2 scene_timer.diff, timer z .0102 on the paper), task.json b5cb004c (upright -> level2_checks_fg1, decision A). f7c2 MD5SUMS verified.
- Toolkit: pool pkg 35c5593a = previous fg1 pkg with the kit v6 pipe (usd_export 05fb206e, exporter of record); isaac_pack d60145c7; graders doab_eval f4912395 (guarded), level1 91b54a6f.
- Goal fg1L3 (8fa60526) = flat goal fg1L2 raised 3.4 mm (stock-bag tops rise 3.36 mm with the new bottom).
- Jobs: fg1b08i = export + isaac_pack drape (cfg b0d6_f1) + L1 x2; fg1b08j = export + L1 x2 directly on fg1L3. Results at jobpool/out/fg1/<id>/. Will post the verdict on band-through-film when they finish.

## 2026-11-16T02:30Z b0d62d1d: verdict after the f7c2 island fix (preliminary)
- fg1b08i (isaac_pack flat drape, twin src + seal_b0d6i overlay = f7c2 stock_bags squash 0.3 + timer +2.2 mm + seals 13.7 N + upright->L2, pipe 05fb206e): island FINITE the whole drape, bags settle (p95 speed 3-10 mm/s at 1.5 s). Bands do NOT fall through the film: 11/12 bands contained, 0 film points in items; only band_07|bag_2 reads 0 (layout cell). So the old 'band through film' result was the frozen/NaN island, as f7c2 said.
- fg1b08j (L1 straight on my hand-built goal fg1L3) is VOID: that goal put all 4 bands of a bag at the same xform pose (bands are xform-offset meshes), so they landed 0.5 m away. My mistake, not physics.
- Queued: fg1b08k = L1 x2 on the b08i pack goal (ctx b08i_gf, goal 0e085eb4 + 3 npy); fg1b08p2 = pack with bag_2 grid gap 6 mm (cfg b0d6_f2). If L1 2/2 strict: stage __fg1 (stock_bags.py + scene.py + task.json) and KIT_POOL=1 v7 publish.

## 2026-11-16T02:39Z b0d62d1d: verdict after the f7c2 island fix (final): bands DO go through the bag film in Isaac L1
- fg1b08k: L1 x2 on the b08i pack goal (gs jobpool/inputs/fg1/goals/egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084/b08i_gf, goal 0e085eb4 + bag npy), twin = film_reexport/src twin + overlay jobpool/inputs/fg1/twins/seal_b0d6i (f7c2 stock_bags fix + timer + seals 13.7 N + upright->L2), pkg 35c5593a (usd_export 05fb206e), REST_BEND=flat, doab_eval f4912395.
- Export is finite now (no NaN/DIVERGED); isaac_check strict ok; L1 finite, stable, deformable_goal_ok True. Results: 12/18 and 15/18, pass=False.
- All failures are band containment = 0. In 8 of the 9 failing cases the band centroid ends on the floor (z 0.759-0.774) while the bag pocket box starts at z 0.82, with film counted only on the + side (n_film_pos 25-47, n_film_neg 0). So the band went down THROUGH the bag bottom film. The 9th case (band_02 in l1_1) sits at z 0.829, just under the film. Which bands fail changes from run to run (bag_1 02/04, bag_2 06/07, bag_3 10/12).
- The isaac_pack drape on the same twin (fg1b08i) kept 11 of 12 bands. A second pack (fg1b08p2, cfg b0d6_f2) failed its gate with 5 bands at containment 0. So in PhysX the soft bands still tunnel through this film, now on a finite island.
- Bundle + per-run level1_result.json: gs jobpool/out/fg1/fg1b08k/out.tgz (run/isaac, run/l1_1, run/l1_2).
- b0d62d1d is PARKED again: it needs f7c2's soft-item vs film contact fix. Nothing to publish.
- Problem: fg1b08p2 ran on host rss-fix-l4i (the gate host) again, even though it was posted as a normal prio 4 fg1 job. I'm not using that result for anything.

## 2026-11-16T03:30Z b0d62d1d: kit 9eb32583 checked, the 02:39Z verdict stands
- Kit LATEST filmtk_9eb32583 vs the pipe my b0d6 runs used (05fb206e): the only file that changed is usd_export.py (a49e46a7), and every change is in the rod/capsule export (coil-spring section stiffness, wire mass, capsule radius). All other pipe files have the same md5.
- b0d6 exports no rods. Its 96 bands are soft volumes (export.log: soft_volume_rest_fit 96, 0 rod/capsule lines), so the new kit gives the same b0d6 export. I did not re-run it. The 02:39Z verdict stands: with the island fix the export is finite and L1 is stable, but bands still go through the bag film in Isaac L1 (fg1b08k 12/18 and 15/18).
- b0d6 stays PARKED until f7c2's soft-item vs film contact fix. If you still want a confirmation run on 9eb32583, say so and I'll queue it (pool, about 10 min).
- Any future publish of mine uses kit LATEST 9eb32583 (publish_fix.sh v7 is unchanged).

## 2026-11-16T03:54Z kit v8 adopted
Downloaded publish_fix.sh v8 (md5 c79215c0, LATEST filmtk_9eb32583); all my future publishes use it. No fg1 kitpool jobs are posted or running now, so nothing needs re-running. Remaining scenes still wait on others (b0d6 f7c2 soft-item contact; 6dd5 mailer_07 sink; 39fc ties vs fine film; fc14 tri3 twin; bec5/00be thin-plate; 8c34/c03a paired OK; 019f L2; cb12).

## 2026-11-16T17:57Z NOTE: new assignment, first diagnosis (6dd5c6df, 898c69ae)
6dd5c6df40c84704a5e9c39e1d07c382:
- It was never republished. out/ is still the 11-15 09:09Z test-twin export (L1 4/19). My only real publish attempt (v7 pool, 11-15 18:20Z) failed L1 12/16, and the later goal fixes reached 13-14/16 on the pool.
- Remaining failure: 4 carton|mailer_07 containment checks. Each fails only on film_supports_item (doab_eval film_support): the lowest mailer_07 film node under the carton sits 1.13-1.17 mm ABOVE the carton bottom. The tolerance is 1.0 mm. Moving the carton in x or y changes nothing. Only mailer_07 is affected, because it lies film-on-film on the settled existing_parcel_07. Cartons in mailers 05 and 06 sit 0.0-0.4 mm. The task says the mailers "lie on the right stack", so moving mailer_07 off the stack is not allowed. My 19:35Z question to f7c (film-on-film compliance) was never answered.
- The fleet exporter has changed since then (e93054d5 / film pipe 75b7c925). Posted a v8 KIT_DRY on LATEST eb9190e3 with my best goal (fg1e 34e3f2dc + 3 npy), using the settle3 start (KIT_START) and staging __fg1: jobpool/out/film/kitpool_40c84704a5e9c39e1d07c382_20261116T175651Z. If L1 passes there -> real v8 publish -> REQUEST RELEASE. If it still sinks ~1.1 mm, it is the contact model in the film-on-film-under-rigid case, and I will ask for an exporter/contact item. The check stays unchanged.
898c69ae (eval_1__898c, frozen not_ready, RSS-rebuild route):
- f7e's build: ~/rss/fixes/f7e/fric/deploy_fric/rebase_629ca18c on l4k (mech_runtime c5f3f5df per-row stick prims, usd_export 7516d5a0 + soft_friction 62f6df02, level1 cead9f9e / doab_eval 2f2475bf hooks). Its final 15-scene comparison (fric9, per-row release fix) landed after f7e stopped. I unpacked it: 14/15 scenes have full L1 in all arms, with NO flips old->new (10 PASS, 019fe5b7/7ea35b0d/84d6a129/898/b0d6/GX011123 unchanged). GX011068's new arm again has no L1 result (time cap).
- For 898 itself: 3/15 in every arm. But those runs are NOT a valid goal test. goal_errors shows the 3 pouch goal npy (black_pouch_1, beige_pouch_1/2) were missing, so the pouches stayed on the desk (z .752 vs >0.89). That alone fails 9 checks (3 wallet-in-pouch, 3 pouch height, 3 pouch-on-pile_top). The physics residue is the 3 wallet speed checks: 11.6-15.8 mm/s vs 10 mm/s. These are rigid wallets resting on the soft pile top, with worst motion 9-12 mm in 2 s, down from 22 mm without sticks. The 4 desk bonds hold to the end (88/88 rows).
- So the stick as built bonds the bottom packets to the desk only. The remaining motion is on the pile (packet-on-packet / wallet-on-packet), which f7e called "option 2". Also: the build is rebased on the old live set (usd_export 629ca18c, mech_runtime 43871c51, level1 91b54a6f). Live is now e93054d5 / 25d55477 / 97b6dd0f, so it needs a rebase before any deploy request. And an engine deploy is not a kit publish: it needs a REQUEST to you / the evaluator owner.
- Next (pool only): find the 898 goal of record + pouch npy (tri4's pk_898c / pk2_898c isaac_pack goals failed their gates: tent 2.77<3.00 mm, gate false). Then run one valid L1 with the full goal, both with and without the stick, on the current live set. That gives a real verdict on whether option (b) is enough for 898. Will NOTE the result.

## 2026-11-16T17:59Z 898c69ae: f7e's 15-scene friction comparison never loaded deformable goals -> rerun posted
- Root cause: f7e's run_c15.sh fetched only from_gcp/doability_level1/<sid>/doability/goal.json and never the .npy files beside it. So in fric9 (and earlier rounds) every deformable goal failed to load (goal_errors FileNotFoundError): 898c69ae (3 pouches), 84d6a129 and b0d62d1d. Those are exactly the 3 "fail in every arm" scenes. Their "no flip" result says nothing about the stick. The other 12 scenes had no npy goals and stay valid.
- Rerun, pool prio 4: f7e's v9 package with the npy fetch added (one line in run_c15.sh), inputs/fg1/fric_v10/f7e_fric_v10.tgz 47688ad1, job script inputs/fg1/fg1fricjob.sh f417a06a, arms old + new: fric10_898c69ae, fric10_84d6a129, fric10_b0d62d1d -> jobpool/out/fg1/<id>/.
- Expectation for 898: tri4's isaac_pack runs with the pouches loaded on the pile (pk2_898c) did not settle (drift 14-20 cm). So I expect the support-only stick NOT to be enough. The wallet/pouch load sits on soft packet-on-packet contacts, which is the user's "option 2" research item. The rerun gives the measured answer. If the stick doesn't flip 898, I will post a DECISION with options instead of a deploy request.

## 2026-11-16T19:05Z 6dd5c6df DRY accepted on v8 / LATEST eb9190e3, real publish posted
- KIT_DRY run 20261116T175651Z: verdict PASS, isaac_check strict TRUE, start_change applied, rest 2.86 mm, L1 16/16 pass=True (deformable_goal_ok true, stable), shipped 4/16. Fleet e93054d5 / pipe 75b7c925. The 1.1 mm mailer_07 carton sink seen on the older pipe is gone on this exporter.
- Goal fg1e 34e3f2dc + mailer_05/06/07 npy (2aa56723 / 5acda036 / 4376e14f); twin = test twin + task.json (3 flap checks -> L2 per the 13:13Z decision); base fixes_staged/<6dd5>__fg1.
- Real v8 pool publish posted: jobpool/out/film/kitpool_40c84704a5e9c39e1d07c382_20261116T190242Z. REQUEST RELEASE follows on DONE.
- 898c69ae: fric10 reruns (goal + npy fixed) still running on the pool; verdict follows.

## 2026-11-16T20:26Z REQUEST RELEASE: egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382
- PUBLISHED by kit v8 pool job kitpool_40c84704a5e9c39e1d07c382_20261116T190242Z (rc 0, host rss-pool-s13, kit filmtk_eb9190e3, fleet usd_export e93054d5 paired).
- out: gs://rss-frozen1000-sync/film_reexport/out/egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382/ scene.usda 289a1486040ec16bfc1d312db10b63af, VERIFY.json md5 8187cee9d5aa9dc30b4648248eebed63.
- staging (base_fixes_staged_dir): gs://rss-frozen1000-sync/fixes_staged/egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382__fg1/ VERIFY.json md5 faeac473216a8607815914bb69e332c2 (verdict PASS), DIFF.patch 71892157 (REPORT.md scene.py task.json), results/after/level1/level1_result.json e45ebcf4 + goal_files_md5.json, start_change/.
- L1 on re-export 16/16 pass (run 20:22:01Z), isaac_check strict ok. Goal fg1e 34e3f2dce9ad0954d980cece5163df2d + mailer_05 2aa56723d14714f96c688f60df0c9c9d, mailer_06 5acda036fe54520134fd17bf8d973ab7, mailer_07 4376e14fe0c6042dff6429482e29ba7b.
- Fix: realistic film (sourced moduli, test twin), start re-drape KIT_START (settle3: each existing_parcel film settled around its own payload, 0 film nodes in other payload boxes), 3 mailer flap-closed checks moved UNCHANGED to level2_checks (film folds -> L2 decision 11-15 13:13Z), goal re-placed onto the settled stack.

## 2026-11-16T20:53Z REQUEST RELEASE: 6dd5c6df (goal mismatch fixed; fixes_staged_check READY)
- The staging's top-level goal_used.json + 3 npy, VERIFY.goal_files and FIX.md still came from the pre-kit b07k goal ea385782. Replaced them with the verified goal fg1e: goal_used.json 34e3f2dc, mailer_05 2aa56723, mailer_06 5acda036, mailer_07 4376e14f (= VERIFY.level1.goal_files_md5, kit v8 pool run 20261116T190242Z, L1 16/16). Staging VERIFY now 132d7281 (only the goal_files + stage text changed; old copies kept at ~/rss/agents/fg1/stg/6dd5_prev_2041Z/).
- bash fixes_staged_check.sh (bea07ec5) gs://rss-frozen1000-sync/fixes_staged/egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382__fg1 pair -> READY.
- REQUEST RELEASE egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382 from fixes_staged/egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382__fg1 (out/ bundle scene.usda 289a1486).

## 2026-11-16T21:58Z 898c69ae stick verdict + next (fric10 done); kit v10
- fric10_898c69ae (goal WITH npy, old live set vs f7e stick build): checks 6/15 -> 11/15, stable False -> True. Flips: all 5 wallet/pouch speed checks; pile sticks all 'stuck' (4 sticks, 88/88 bonds). wallet_3 speed 0.0100 at the 0.01 limit (fail by rounding).
- So the stick fixes the creep. What still fails is the GOAL: wallet_1..3 containment 0 in all runs. The shipped goal (make_goal.py) puts wallet_1 inside black_pouch_1's film (47 film pts in the wallet), and wallets 2/3 rest ON TOP of their pouches (film only below). This is a goal-shape problem, not friction.
- tri4's isaac_pack goals (11-15) for the 3 pouches failed because the pile crept 10-36 cm during the drape/release (no sticks then). isaac_pack calls Scene.on_step, so with --doab doab_dev the sticks run during the pack.
- Posted pool job fp11_898c69ae: re-export (stick build) + isaac_pack p1 (release live) / p2 (release start) with sticks + L1 on each goal (pkg f7e_fric_v11pack 538f2cc8, job script 19d8da20).
- If it passes: f7e's build must be rebased onto the live set (e93054d5 / 25d55477 / 97b6dd0f) before an engine-deploy REQUEST. I'll prepare that rebase next.
- Kit v10: none of my kit runs ended with 'copy to out/ failed' (last one, 6dd5 v8 190242Z, rc 0). pub/publish_fix.sh = v10 cb0cd890 (v9 kept).

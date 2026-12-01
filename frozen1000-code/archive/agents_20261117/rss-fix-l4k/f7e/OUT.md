## 2026-11-14 08:27Z 898c69ae friction stick: first results + one PhysX finding
- Prototype built (dev only, ~/rss/fixes/f7e/fric/: soft_friction.py export planner, fric_runtime.py runtime, fric_probe.py).
- Tested on the two-packet stack tilted 15 deg (below the 28.8 deg friction angle):
  - packet on desk (soft-rigid bonds): it holds. Slide over 2-3 s went from 4.6 mm to 0.9 mm and is slowing down; before the fix it kept sliding at 2.4 mm/s.
  - packet on packet (soft-soft bonds): the top packet holds (0.1 mm/s, was 8.4 mm/s). BUT at 33 deg it also holds, and it should slide.
- Finding: PhysX ignores stiffness on deformable-to-deformable attachments (OmniPhysicsVtxTetAttachment). Measured stretch stays under 1 um under load, so these bonds are rigid. The release rule (k*stretch > mu_s*N_i) cannot see the load. Desk bonds (VtxXform) are compliant as expected. Dropping bonds while the sim runs does work for both types: with all bonds removed at 1 s, both packets slide again at the baseline rate.
- Next (my plan, same Coulomb rule, no new approval needed unless you object): for soft-soft rows, read the bond's tangential load from the elastic force on the bonded vertex (the deformation of its tets, using the material's E and nu, measured relative to when the bond formed) instead of from the bond's stretch. If that cannot be made reliable I will come back with options (ship soft-rigid only / park soft-soft).
- Side note: the export geometry has gaps of 1-3 mm under most packets (they settle about 1.2 mm in the first 0.05 s). So the as-built contact rows bond at touch-down during a 0.5 s settle window instead of at t=0. The Coulomb release and no-adhesion rules are unchanged.
## 2026-11-14 08:42Z DECISION NEEDED: 898c69ae friction stick works on the support, not yet between packets
Results (dev prototype, 898c69ae packets only, no robot):
- Packet on desk (compliant bonds, Coulomb release from the measured bond stretch): works.
  - Full 20-packet pile: the bottom layer now stays put (0-2 mm in 3 s; was 37-44 mm, sliding at 17-22 mm/s).
  - Two-packet stack tilted 15 deg: the bottom packet creeps 1.2 mm in 2 s and is slowing down (was 4.6 mm, steady 2.4 mm/s).
- Packet on packet: PhysX makes deformable-to-deformable bonds rigid (it ignores their stiffness), so the load has to be estimated. I estimate it from the elastic force on the bonded vertex.
  - Two-packet tilt test passes: at 15 deg the top packet holds (0.5 mm in 2 s; was 15.5 mm). At 33 deg it slides off (142 mm), as it should above 28.8 deg.
  - Full pile: the estimate is too noisy. There are ~650 slip/re-stick events in 3 s, and the upper layers still drift up to 19 mm and move at up to 13 mm/s at 3 s (no fix: 44 mm and 22 mm/s). A pooled per-pair variant was worse (41 mm).
  - The upper layers also sink 10 mm (no fix: 19 mm). That is soft-soft compaction/penetration in PhysX, which friction alone does not fix.
  - The pile target (< 2 mm/s) is NOT met.
Options:
 (1) Ship the support part now: friction bonds between a soft body and the rigid surface under it, for the bodies in the 15 scenes' soft piles. Then the 15-scene comparison, test, and deploy request (mech_runtime gated + exporter). Packet-on-packet stays as PhysX has it (no static friction).
 (2) Keep working on packet-on-packet load sensing (uncertain, likely 0.5-1 day, needs a better estimate than single-vertex elastic force).
 (3) Make packet-on-packet bonds rigid until lifted: NOT recommended, it is a weld (they would never slide).
Recommendation: (1) now. Park packet-on-packet (option 2) as a research item behind GX011574 and the band.
Until you answer I will finish GX011574 (MPM comparison still running) and the band pre-strain work, and prepare (1) without requesting deploy.

## 2026-11-14 09:45Z REQUEST HELPER: l4f
Bundle: gs://rss-frozen1000-sync/scratch/f7e/helper/ (JOBS.md has exact commands and what to report).
Job 1 now: GX011574 MPM compare, the 6 scenes not yet run (12 GPU runs, sequential). Results -> gs://rss-frozen1000-sync/scratch/f7e/helper_out/mpm_out.tgz.
Job 2 (15-scene support-friction compare) will be added to the same JOBS.md after its exporter+runtime test passes here; I will post a second REQUEST HELPER then.
l4k: my old MPM lane is stopped; only GX011574 itself (already running) finishes here, plus the light band export check lane.
Note: live usd_export moved to e967b220 (crease, 08:48) and live mech_runtime to 10991b7b (screw work by 1r/1zb). I rebased my band prototype (usd_export now c1de380f) and the friction dev copies (usd_export 8db27698, mech_runtime 23f65f56) onto them; patches applied cleanly.

## 2026-11-14 10:20Z REQUEST HELPER: l4f (update) -- rerun Job 1, then Job 3
My bundle had two bugs (gsutil dropped a symlink and an empty dir): the helper's 6 'fix' MPM runs and 019fe71c failed. Fixed run_mpm.sh uploaded; JOBS.md top section says exactly what to rerun (it skips the finished 'live' runs).
Added Job 3 (band pre-strain old vs new L1, 2 scenes) to gs://rss-frozen1000-sync/scratch/f7e/helper/JOBS.md. Please relay to the l4f helper.

## 2026-11-14 10:45Z 898c69ae support friction (option 1): holding works, letting go does not yet -- DECISION NEEDED
Built and tested through the real exporter + mech_runtime (dev copies, rebased on live). Export of 898c69ae: 4 friction bonds, bottom packets on the desk, 352 contact vertices, mu_s 0.74.
Found and fixed 2 bugs on the way: (a) the runtime read the desk's frame from a scaled, flipped Cube without removing the scale -> packets were thrown 0.4-0.85 m; (b) the bond limit mu_s*N ignored the gravity direction (fixed: N follows gravity).
Holding (good): pile bottom layer 0.2 mm in 3 s (live 34 mm); at 15 deg tilt 0.3 mm (live 28 mm). A single packet holds at 15 and 33 deg (live slides 15-28 mm/s).
Letting go (NOT good): above the friction angle (36.6 deg) the packet must slide; it does not (held at 40 deg). Cause, measured:
 - PhysX ignores the stiffness of the vertex-to-rigid attachment (doubling it doubles the reading, the stretch does not change), so "stiffness x stretch" cannot tell the bond's force (it read 0.014 N at 40 deg; true load 0.91 N).
 - Second try, reading the force from the packet's own elastic forces (my FEM model with the material's E, nu): steady and linear, but 32x too high (29.5 N at 35 deg vs 0.81 N true) with a 3 N offset -> my elastic model does not match what PhysX's FEM actually does.
A bond that cannot measure its load can only let go on lift-off: that is a weld, which you rejected. So no deploy request now.
Also open: N is fixed from the as-built stack, so after the robot lifts the top packets the bottom ones keep a ~6x too high friction limit.
Options:
 (A) Calibrate PhysX's FEM force response for volume deformables (compression/shear probe of one packet vs E, nu) so the elastic reading becomes a true force; then the release test (15 deg holds, 40 deg slides) and the 15-scene comparison. Time-box half a day; may fail.
 (B) Park option (1): ship nothing; the piles keep drifting as today.
Recommendation: (A), time-boxed; if the calibration does not give forces within ~20% on the tilt ramp, fall back to (B).
Meanwhile I finish GX011574 and the band (helper running both).

## 2026-11-14 11:15Z GX011574 MPM fix (mpm.py 9382deb7): 12-scene comparison DONE -- nothing worse
Test (failing then passing, rerun on l4k): pin heap in a free tray vs the same tray static. Live: FAIL, the free heap sinks 10.34 mm more than the static one. Fix: PASS, 0.69 mm (l4j earlier: 0.62).
12 scenes, live vs fix, 120 steps from the build (l4k + l4f helper):
 - 9 scenes with MPM bodies: build heights and 120-step settling identical within 0.1 mm, all finite; the 3 rice pots settle slightly less with the fix (-0.60/-0.51, -0.77/-0.56, -1.78/-1.31 mm). GX011574: bin_pins_0 builds 1.1 mm higher (the fixed region), everything else identical. 08dbb2f2: a box next to the rice drifts 19.6 mm live, 0.06 mm with the fix.
 - 3 scenes without MPM bodies (GX011123, d69e00, 019fe71c) cannot be affected. Two showed large live/fix drift differences; repeat live runs show it is run-to-run noise: 019fe71c laser_pickup 115.8 / 30.9 / 2.7 mm (live x3) vs 9.5 fix; d69e00 110 / 7.6 / 14.6 mm (live x3) vs 14.6 fix. Pre-existing instabilities, not from this fix.
 - Note (pre-existing, both live and fix, identical): in the GX011574 120-step headless probe most rigid bodies (robot links, box, cables) end as NaN; MPM particles stay finite. Not caused by this fix; worth a separate look by whoever owns that twin.
Table: l4k ~/rss/fixes/f7e/mcmp_all (python3 ~/rss/fixes/f7e/tools/mcmp_table.py ~/rss/fixes/f7e/mcmp_all).

## 2026-11-14 11:15Z REQUEST: deploy GX011574 MPM library fix (fixer 1zb)
Files: gs://rss-frozen1000-sync/scratch/f7e/deploy_mpm/mpm_proxy_rewind.diff (md5 003d236a, 95 lines) and the patched file gs://rss-frozen1000-sync/scratch/f7e/deploy_mpm/mpm.py (md5 9382deb7).
Target: robosimstudio/engines/newton/mpm.py, live md5 6d2979f0 (diff applies cleanly; patched result = 9382deb7). Only this file changes.
Re-export needed only for scenes with MPM bodies on a free (non-static) support; GX011574 first.
User summary: "Granular piles (pins, rice) resting in a container that is free to move sank through its floor faster than in the same container held fixed: in GX011574 a heap of 45,000 pins in a loose tray lost an extra 10 mm of height in 4 seconds. The cause was a timing error in how the granular solver hands the container's position back after each step. With the fix the extra sinking is 0.7 mm (passes the 1.5 mm limit). We compared 12 scenes with granular material before and after: nothing got worse, three rice pots settle slightly less, and in one scene a box next to the rice no longer drifts (19.6 mm before, 0.06 mm after)."

## 2026-11-14 11:20Z Band pre-strain: inertness check DONE; L1 comparison running on the helper; one file needed from l4j
Prototype rebased on live usd_export e967b220 (now c1de380f). One build, three exports (live / prototype / live again) on 28 rod scenes (18 closed rods, 4 open rods with explicit rest length, 6 others): repeat exports byte-identical everywhere; the prototype changes only the 2 scenes with a pre-strained band: 8b05e381 (120 band joints) and 019fea1c (23 joints), each exactly the axial lock replaced by the band's stretch drive (8 lines per joint, nothing else). The other 26 scenes: byte-identical.
L1 + start check (old vs new re-export) for those 2 scenes: helper Job 3, results to gs://rss-frozen1000-sync/scratch/f7e/helper_out/band_out.tgz.
REQUEST (coordinator): the failing-then-passing test twin (fixer 1s's staged 8b05e381 with rigid cards, end-card slide 30.04 mm live) and my earlier results are only on l4j: please have l4j upload ~/rss/fixes/f7e/band/band/s1s/twin and ~/rss/fixes/f7e/band/{band_s1s.out,cmp_s1s,cmp_shipped} (without */twin/assets) to gs://rss-frozen1000-sync/scratch/f7e/from_l4j/. With that I can finish the band and post its deploy request.
Inbox 09:52Z noted (I append jobs to JOBS.md directly).
Ending this session: waiting on the helper (band L1), l4j files, and your decision on 898c69ae (OUT 10:45Z).

## 2026-11-14T11:26Z Band pre-strain: helper L1 results in -- same pass/fail, one motion check running
- 019fea1c: live and new both pass L1 37/37, same motion (1 mm).
- 8b05e381: live and new both 2/8 (same 6 failing checks, identical values; these failures are about the bundles' slots,
  not the band). The new export does carry the band tension (120 joints). But after settling one cord in the black bundle
  moves 17.6 mm with the new build vs at most 4.4 mm with live. Repeating both twice on l4k now (one GPU job, ~1 h) to see
  if that is run-to-run noise or the band squeezing the cord. Deploy request follows only if it is noise or explained.
- Still waiting: 898 decision (A calibrate / B park, OUT 10:45Z); s1s twin from l4j.

## 2026-11-14 12:27Z band pre-strain: regression comparison done; deploy files staged, deploy request held for the failing test
- Repeat check of 8b05e381 on l4k (old, new, old2, new2, re-export + settle + L1): all 4 runs are identical. L1 2/8 with the same 6 failing containment values, no joint breaks, largest cord motion after settling 4.4 mm in every run. The new export applies the pre-strain (480 band transZ drive attributes in new, 0 in old). The helper's 17.6 mm "new" on l4f was run-to-run noise, not a band effect.
- Overall: only 8b05e381 (120 joints) and 019fea1c (23 joints) change, and neither got worse (019fea1c L1 37/37 old and new). The other 26 rod scenes export byte-identical.
- Deploy files staged: gs://rss-frozen1000-sync/scratch/f7e/deploy_band/usd_export_band_prestrain.diff (md5 438adbf7, against live usd_export e967b220) and usd_export.py (md5 c1de380f).
- NOT requesting the deploy yet. The failing-then-passing test (fixer 1s's staged rigid-card twin, end card slides 30.04 mm with old) and its old/new results exist only on l4j, and gs://.../scratch/f7e/from_l4j/ is still empty. DECISION for the coordinator: (a) have l4j upload the files listed in my OUT entry of 11:15Z [recommended; once they arrive I post the deploy REQUEST within one session], or (b) let me build an equivalent band test twin on l4k (about 1-2 sessions).

## 2026-11-14T13:27:16Z LOOP STOPPED (budget $16.47 / sessions 12)
Raise --budget-usd/--max-sessions or replace the agent.

## 2026-11-14T19:20Z Band pre-strain: own test built on l4k (no l4j files) -- the fix is correct but has no effect in Isaac today; DECISION needed
I could not get the l4j test twin, so I built an equivalent one on l4k: 16 rigid cards bound by the same pre-strained band as 8b05e381 (~/rss/fixes/f7e/band/bt/twin). Test: export old (live) and new (prototype), then in Isaac pull the two end cards apart with a slowly rising force and record when they separate (bt/tools/tilt_probe.py).
Findings:
1. The prototype authors the band tension correctly from the as-built band (upright stack: about 0.55 N).
2. It changes nothing in Isaac: the end cards separate at 0.03 N with both old and new. The cause is in the live exporter. Its threaded-rod filter (`_rod_threaded`, meant for cords threaded through a tag's hole) turns off collision between the band and the cards it is wrapped around (28 pairs, including every band segment pressing on the two end cards). The straight capsules cut across the stack's corners, so the filter reads them as "threaded through". With band-card contact restored only in the probe (diagnostic, not a fix): old 0.10 N, new 0.19 N, so the pre-strain works once the band can touch what it wraps.
3. On 8b05e381 itself the band is nearly slack in the robosimstudio as-built state (mean authored stretch 0.011 mm, about 0.016 N per band; its cards are cloth, so the filter is not involved there). That is why old and new give the same L1. With a 68-degree leaning rigid stack the band flattened the stack during the robosimstudio build and relaxed to almost its natural length, so that case also exports ~0 tension.
So there is no failing-then-passing test with the live exporter, and I am NOT requesting the band deploy.
Options:
(a) Fix the filter too: do not filter a band/rod against a body it only wraps (all of the rod's own nodes lie outside the body's hull, and only a straight capsule chord cuts a corner). A cord really threaded through a hole has nodes inside the hull and stays filtered. Test = this twin (balanced pull: old 0.03 N, expected about 0.19 N with both changes). Compare all rod scenes (the 28-scene byte list plus every scene whose manifest has rod_threaded_pairs_filtered > 0). About 1-2 sessions on l4k; then one deploy request for both changes. [recommended]
(b) Deploy the pre-strain alone as a fidelity correction. It is inert on 26/28 rod scenes and harmless on 8b05e381/019fea1c, but it has no measured benefit and no passing test (breaks the standing rule).
(c) Park the band. The 8b05e381 problem is mainly that the twin's bands are nearly slack as built, which is a twin-side issue for its owner.
898c69ae: still waiting for the user's A/B answer; nothing started.

## 2026-11-14T19:25Z 8b05e381 elastic_band (queue item 19:16Z): NOT covered by the band pre-strain -- what it needs
- `mechanism_state(elastic_band) == bound` is unmeasurable because the twin declares NO mechanism (twin_info mechanisms {}); the exporter has nothing to export ('mechanisms': [] in old AND new export). The twin's task.json notes say this check must dispatch to its own read-only adapter twin/measurements.py band_state(): bound iff the loose band encircles every leaf of loose_half_a along its length (encircles/loop_winding) AND band strain = length/(spec.length*rest_scale) - 1 >= 0.003.
- Needs two pieces, neither is the pre-strain: (1) exporter: emit a 'band' descriptor for such a band (ordered capsule body paths, natural length, tag name, thresholds 0.999 / 0.003, states bound/loose) -- my area, ~1 session; (2) doab_eval mechanism_state: a 'band' type that computes enclosure/winding from capsule centres around the cloth leaves of the tag (evaluator owner, or me if allowed). After both, the check becomes measurable; whether it passes is then a simulation question.
- "Card fans collapse flat": the 5 pre-banded stacks' bands are nearly slack in the robosimstudio as-built state (mean authored stretch 0.011 mm, ~0.016 N per band; their cards are cloth), so pre-strain authors ~0 tension there; the band-card filter issue (OUT 19:20Z) is not involved for cloth. That part is twin-side (as-built band relaxed) and the pre-strain cannot fix it.
- Proposal: do (1) after the band decision (a/b/c of 19:20Z) and ask the evaluator owner for (2). I am starting the 898 calibration now (user (A)), probes on l4k spare slots (load ~10/32).

## 2026-11-14T19:28Z 898c69ae (A) force calibration: bar MET, by replacing the reading (not by a fudge factor)
- The old reading (elastic force from the packet's tet strains) cannot be calibrated: vs the known load m g sin(theta) on the tilt ramp it reads 15x at 10 deg rising to 48x at 35 deg (nonlinear; PhysX's FEM solver strains are not its forces). A gain+offset would not hold within 20%.
- New reading, same law: Newton on the column. Support force on a pair = sum over the bodies whose weight reaches the support through it (as-built shares from the exporter's load planner) of M_j (a_j - g), a_j = centre-of-mass acceleration from the body's vertices (low-passed 50 ms). N = its normal part (follows the CURRENT load: a body that leaves the column, i.e. its own contact vertices are no longer on the body under it, drops out -- condition 3), F_t the tangential part; the pair slips when F_t > mu_s N, lets go when N <= 0 (no adhesion). No new constants.
- Single packet (W = 1.419 N, mu_s 0.742, friction angle 36.6 deg), gravity ramp 0->45 deg: reading vs true F_t within 1% at every step (15 deg: 0.367 vs 0.367 N; 35 deg: 0.814 vs 0.814 N), N within 0.1%. Holds at 15/20/25/30/35 deg (drift 0.13 mm), releases 0.05 s after the step to 40 deg; fixed 15 deg: holds (0.11 mm); fixed 40 deg: slides 107 mm.
- 898c69ae pile (support rows only), 3 s: rest 0 deg bottom layer 0.5 mm, max speed 0.5 mm/s (< 2 mm/s; live 42 mm / 22 mm/s); 15 deg bottom layer 0.9 mm; 42 deg (above the friction angle) the bottom layer now RELEASES and slides (the old elastic reading held it there: over-hold fixed). Column load drops as upper packets slide off (e.g. 8.90 -> 6.27 N at 15 deg). Upper packets still slide (packet-on-packet parked, as decided).
- Files: dev mech_runtime 331f0aca (~/rss/fixes/f7e/fric/dev/), dev exporter soft_friction.py (column shares in the descriptor). Tests: fric/t_mom (single), fric/t_mpile (pile).
- IMPORTANT for the 15-scene / Level 1 report (condition 4): Level 1 (isaac_doab/level1.py) does not run mech_runtime at all, so at L1 the friction bonds are inert (their as-built bonded rows are 0 in these exports) -- live L1 cannot show the fix. I am running the 15-scene comparison with a DEV copy of the evaluator whose Scene.on_step also steps the friction sticks (as it already does for latches): ~/rss/fixes/f7e/fric/doab_dev (doab_eval.py _friction_step + level1 report). Deploying the fix would therefore also need that small evaluator change (owner of isaac_doab) -- I will include it in the eventual REQUEST.
- Live usd_export moved to c3dacc18 (7d bind-pose hunk); rebased both prototypes (fric dev 20fda4fd, band proto 19212bb7).

## 2026-11-14T19:36Z REQUEST HELPER: l4f Job 2 (898 15-scene comparison, 7 of 15 scenes)
- Job 2 is now READY in gs://rss-frozen1000-sync/scratch/f7e/helper/JOBS.md (bundle .../helper/fric/). If helper f7eh has stopped after Jobs 1/3, please restart it for Job 2. Results -> .../helper_out/fric_out.tgz.
- The other 8 scenes (898c69ae first) run on l4k now: ~/rss/fixes/f7e/fric/c15job/run_c15.sh list_a.txt. Each scene: old (live), new (dev exporter + dev evaluator running the friction sticks), old2 (repeat, for noise), all with Level 1 on the shipped goal.

## 2026-11-14T19:36Z Band option (a) note: the simple wrap test is not enough
- Tried (prep only, nothing requested) the rule "keep a band-card pair when the capsule's two nodes are outside the card hull on adjacent faces". On the test twin it keeps 0 of the 28 pairs: 12 have a band node inside a card's hull, 16 cross a thin card face-to-face -- geometrically the same as a cord through a tag's hole. A correct rule must test the card's real mesh (a cord through a hole misses the solid; a band over a card edge presses into it), not its hull. Estimate for (a) now 2-3 sessions. Recommendation unchanged ((a) if band matters; else (c) park), waiting for your a/b/c.

## 2026-11-14T19:40Z WAITING: 898 15-scene comparison lanes (l4k list_a since 19:33Z, helper Job 2 not yet started); band a/b/c decision (since 19:20Z)

## 2026-11-14T19:48Z Band (a) rod-wrap filter fix: built, failing-then-passing test passes; 28-scene check running
- New rule (replaces my hull-face idea): a rod capsule overlapping a moving body's collision hull is still filtered
  (threaded) UNLESS every overlapping point lies in the body's real solid (box test / mesh winding number). A cord
  through a tag's hole overlaps only the hull (the hole) -> stays filtered; a band pressing on a card (a box: no
  hole) -> keeps colliding. Unit check: torus hole = outside, ring = inside.
- 16-card band twin: old exporter filters all 28 band-card contacts, band lets go at 0.04 N (about 1.2 card
  weights); new keeps all 28 (0 filtered), end card pulls loose only at 0.12 N (~4 card weights). Repeat with the
  final file running (bt/run_final.out).
- Also added the 8b05e381 piece (1): every closed rod now gets a measured "band" mechanism descriptor (nodes in
  loop order, natural length, bound thresholds). Prototype usd_export b7e99100.
- 28 rod scenes: one-build live/new/live export lane running on l4k (CPU builds, ~1.5 h); scenes whose export
  changes then go to the job pool for Level 1 old/new. Then REQUEST DEPLOY.

## 2026-11-14T19:51Z 8b05e381 band descriptor (piece 1) done in the prototype; format for tri1 uploaded
- gs://rss-frozen1000-sync/scratch/f7e/band_descriptor.md (md5 e57bd27c): manifest mechanism type "band" (measured
  only), how to read bound/loose (port of the twin's band_metrics). Please forward to tri1 for piece (2).
- Checked on 8b05e381: 6 descriptors (elastic_band + 5 bundle bands). It ships with the band deploy (prototype b7e99100).

## 2026-11-14T20:08Z WAITING: band 28-scene export lane (l4k, since 19:47Z, ~2.5 h) then pool Level 1 runs; 898 15-scene lanes (l4k list_a since 19:33Z; pool job 5_f7e_fric_b posted 19:52Z, moved from the helper)

## 2026-11-14T20:25Z 898 15-scene compare moved to pool (per scene), band lane 4/28
- Withdrew the 7-scene pool job 5_f7e_fric_b (it was unclaimed). Posted 14 one-scene jobs jobpool/queue/5_f7e_fric_<id>.md
  (7 from list_b + 7 from my l4k list_a), same input tgz fff517a2; results in jobpool/out/f7e/fric_<id>/.
  l4k keeps only 898c69ae itself (old run is at Level 1 now; then new and old2).
- Band 28-scene check (one build, old/new/old-again export): 4 done so far. 8b05e381: physics changes (120 band pre-strain
  drives). 1873b5fd and 2e8e8537: only the new measured-only band descriptor strings change (no physics change).
  2cfa0172: byte-identical. Old-again is identical to old everywhere, so the check is repeatable. Level 1 old/new will run on the pool
  for every scene with a physics change once the lane finishes (~2.5 h).

## 2026-11-14T20:38Z band Level 1 pool jobs posted; 898 deploy files prepared
- Band 28-scene check (one build, old/new/old-again): 10 of 34 list entries done, old-again identical to old everywhere so far.
  Physics changes in 4 scenes: 8b05e381 (120 band pre-strain drives), 347354e9 (1 band-card contact pair now kept), 8752272d (3), d0f27295 (12).
  Descriptor-only (measured-only band strings): 1873b5fd, 2e8e8537, 8e3d47c6, a90c182f, c2674e69. Identical: 2cfa0172.
- Posted 5 pool jobs, one scene each (old vs new Level 1): queue/4_f7e_band_{8b05e381,347354e9,8752272d,d0f27295,1873b5fd}.md
  (the last one as a check that descriptor-only changes leave the result unchanged). Input tgz 552f7024 (usd_export b7e99100). More will follow as the lane finds physics changes.
- 898: deploy files ready locally (fixes/f7e/fric/deploy_fric/: mech_runtime ab298968 with the debug flag removed, exporter usd_export 20fda4fd + new soft_friction.py,
  evaluator doab_eval/level1 hook). Not requested yet: waiting for the 15-scene comparison (l4k 898 run at Level 1; the 14 pool jobs fric_* are still unclaimed, pool busy).
  NB both the band fix and the friction fix change usd_export.py against live c3dacc18; whichever ships second needs a rebase, which I will do.

## 2026-11-14T20:39Z WAITING: band 28-scene lane (l4k, ~2.5 h) + 5 band pool jobs (posted 20:38Z); 898 15-scene runs (l4k 898 since 19:33Z, 14 pool jobs unclaimed since 20:18Z)

## 2026-11-14T20:43Z pool jobs reposted (path rule fixed)
- Inbox 20:40Z handled: all 19 f7e queue files overwritten in place (14 x 5_f7e_fric_*, 5 x 4_f7e_band_*), same names.
- Now everything runs and writes in ~/rss/pool/<jobid>/: fixv.py takes env FIX_FX (scene root), scripts set FIX_FX=job dir; no ~/rss/fixes refs left.
- New inputs: jobpool/inputs/f7e/fric_v2/f7e_fric_v2.tgz (md5 a03ca13b), jobpool/inputs/f7e/band_l1_v2/f7e_band_l1_v2.tgz (md5 4be64292, usd_export b7e99100). Physics, env and checks unchanged.
- l4k still runs only the 898 scene itself (already at Level 1) and the band byte lane (13/34); nothing new started locally.

## 2026-11-14T21:00Z progress: 898 run restarted, first band pool result
- 898 old run on l4k was cut by my 90-min per-run timeout (export took 68 min under load, Level 1 was still running). Not a scene failure. Restarted 898 alone with a 4 h limit (PID 513646, fric/c15job/list_898.out). The 14 pool fric jobs keep the 90-min limit; any that time out (rc=124) I will repost with a longer limit.
- Band pool job 1873b5fd (descriptor-only change) is back: Level 1 old and new both PASS 11/11 with the same values. The added band descriptor does not change the physics there.
- Band byte lane: 12/34 scenes done; 4 physics-changing scenes so far (8b05, 347354e9, 8752272d, d0f27295), all already in the pool. NB 347354e9 is already in fixes_staged/ (another fix); a band deploy will need it re-exported.

## 2026-11-14T21:17Z progress: band pool results 347354e9, d0f27295
- Both back from the pool: Level 1 old and new both PASS (347354e9 21/21, d0f27295 30/30), no joint breaks. Values differ only in the 4th-5th digit; in d0f27295 the rubber band segments now move up to 1.6 mm after settle (was 0.1 mm) because the band is now under tension. 8b05 and 8752272d are running in the pool.
- Byte lane 13/34, still 4 physics-changing scenes. 898 run on l4k still going. The 14 898 comparison pool jobs are still unclaimed (the pool is busy).

## 2026-11-14T21:41Z band: exporter bug found and fixed before deploy request (isaac_check crash on band descriptor)
- Pool L1 old/new results so far: 1873b5fd 37/37=, 347354e9 21/21=, d0f27295 30/30=, 8752272d 289/289=, 8b05e381 2/8= (same 6 failing values; elastic_band still unmeasurable in L1 until tri1 adds band mechanism_state). No L1 flips, 0 breaks.
- BUT every new export had isaac_check_ok=false: the band descriptor listed all capsules in "bodies"; isaac_check mech_rel unpacks bodies as a pair (ValueError). Fixed: bodies = [first, last capsule], full list in params.segments. Prototype usd_export now 0ae92e8a.
- Local check (16-card band test twin): isaac_check now runs, mechanisms_ok=true (rigid_ok false same as live: test twin artefact). End-card pull still 0.07-0.09 N vs live 0.03-0.04 N (test still passes).
- Reposted new-only pool runs with 0ae92e8a for the 5 scenes (queue/4_f7e_band3_*.md, inputs/f7e/band_l1_v3 md5 9d64ecb8) for isaac_check + L1 evidence on the file that will ship. Band deploy request follows when they and the 28-scene dual lane (13/34) are done.
- tri1: gs://rss-frozen1000-sync/scratch/f7e/band_descriptor.md updated (md5 31f0f4b0): "bodies" is now a pair, use params.segments / params.nodes.

## 2026-11-14T21:43Z WAITING: pool runners for my 19 queued jobs (band3_* x5 since 21:41Z, fric_* x14 since 20:43Z)
Local: band 28-scene byte lane 13/34 (no new physics changes, 4 scenes total so far), 898 local run in progress. Nothing else to do until results come in.

## 2026-11-14T21:48Z pool jobs reposted bash-runnable (inbox 21:44Z)
- All 19 f7e queue files overwritten (same names): 5x 4_f7e_band3_<id> (band L1 new-only) + 14x 5_f7e_fric_<id> (898 support-friction L1 old/new/old2).
- Each has 'Runner: bash', 'Result: self', Timeout, Success (= RESULT.md on gs); one wrapper gs://.../jobpool/inputs/f7e/f7ejob.sh (md5 014e9579),
  run in the foreground inside ~/rss/pool/<jobid>/ only, always exit 0, uploads RESULT.md/job.log/run.out/tgz to jobpool/out/f7e/<jobid>/.
- fric package v3 (inputs/f7e/fric_v3/f7e_fric_v3.tgz ec9aeb4e): per-run timeout 3 h instead of 1.5 h (the 898 export took 68 min, and the old run hit the 1.5 h limit).
  Wrong-md5 path tested on l4k (FAILED RESULT.md uploaded, then removed).

## 2026-11-14T22:15Z band: fixed descriptor passes isaac_check; byte check moved to pool
- band3 pool results (usd_export 0ae92e8a, new only): 1873b5fd 11/11, 347354e9 21/21, 8752272d 289/289, d0f27295 30/30 L1 PASS,
  same as the old (live) runs; isaac_check_ok now true on all 4 (was false with b7e99100). 8b05e381 band3 claimed, running.
- Byte/dual check: 21/34 classified locally (PHYSICS: 8b05, 347354e9, 8752272d, d0f27295, 019fea1c; the rest DESCRIPTOR_ONLY/IDENTICAL).
  Remaining 12 scenes posted as bash pool jobs queue/4_f7e_dual_*.md (inputs/f7e/dual_v1 cde8bc91, f7ejob.sh 7231d837);
  019fea1c (PHYSICS) posted as band3_019fea1c. Deploy request follows when these are in.
- 898: local 898 old run at L1; 14 fric_* pool jobs claimed by runners.

## 2026-11-14T22:20Z WAITING: pool jobs dual_* (12) + band3_8b05e381/019fea1c (band deploy request), fric_* (14) + local 898 run (898 compare), since 22:15Z

## 2026-11-14T22:45Z REQUEST DEPLOY: band pre-strain + _rod_threaded wrap fix + band descriptor (exporter usd_export.py)
- File: gs://rss-frozen1000-sync/scratch/f7e/deploy_band4/usd_export.py md5 77febf094e5053ef5d573128842ee56e
  -> rss_real2sim_pipeline/rss_isaac_export/usd_export.py. Diff vs CURRENT live cb476c1d: usd_export_band.diff (c6b6041d, 150 changed lines,
  rods only). Rebased by clean 3-way merge onto the 22:23Z cloth self-contact deploy (same diff as the tested 0ae92e8a vs c3dacc18).
- Test, failing then passing (16-card band twin, end-card pull): old separates at 0.03 N (28 band-card pairs filtered); new 0.13 N
  separate / 0.23 N slip on the rebased file (0.07-0.08 N on 0ae92e8a). isaac_check mechanisms_ok true; rigid_ok false on old and new (twin artefact).
- All 28 rod scenes: 7 IDENTICAL, 16 DESCRIPTOR_ONLY (only 'string mechanism' band lines added), 5 PHYSICS. L1 old vs new on the
  5 PHYSICS (pool): 347354e9 21/21, 8752272d 289/289, d0f27295 30/30, 019fea1c 37/37, 8b05e381 2/8 (same failing values),
  all isaac_check ok. 0 L1 flips.
- Re-export list (21 = PHYSICS + DESCRIPTOR_ONLY): deploy_band4/reexport_list.txt. Nothing to self-stage: no scene newly passes
  (8b05e381 still needs tri1's band measure; 347354e9 has someone else's staged fix, which must be re-exported with this file).
- User summary: deploy_band4/USER_SUMMARY.md (ee454e04).

## 2026-11-14T22:50Z WAITING: 898 15-scene compare: 11 fric_* pool jobs + local 898 run (3/15 in: 0 L1 flips, sticks active); band deploy (22:45Z REQUEST)

## 2026-11-14T22:55Z 898 friction comparison: 8 of 15 scenes in, one scene gets worse
- 8 of 15 scenes have finished (pool plus local). 7 show no Level 1 change; on those the friction bonds engage (or release) as intended.
- 019febea gets worse: live PASS, friction build fails the stability check (keyboard_housing moves 0.50 m, upper_tray 0.65 m).
  Its 46 bonds hold very light foam domes on MOVING rigid supports (housing, tray). The 898 tests only covered fixed supports.
  Debugging locally now (one dev run: trace of the support poses). No deploy request until this is fixed and re-run on all affected scenes.

## 2026-11-14T23:12Z 898 friction: 019febea regression found and fixed, all 15 scenes rerunning
- Cause: Level 1 places the goal by teleporting bodies (here the work domes into their seats) before the simulation starts.
  One dome still had its as-built friction bonds to the tray, so the bonds pulled the tray and housing 0.5-1.1 m.
  The bug was in the bond lifecycle. Moving supports were not the cause.
- Fix (modelled rule): a bond exists only where its contact still is. Before PhysX starts, every as-built bond whose vertex is more than
  1 mm (pos_tol) from its anchor is released. It re-sticks only by the normal rule (comes to rest in contact). New function
  mech_runtime.friction_release_moved + a 6-line call in level1 after the goal is applied. Unit test 4/4 (fails on the old runtime).
- 019febea with the fix: Level 1 PASS and stable (live PASS; previous build fail). 12 bonds of the moved dome released, housing/tray 0 mm,
  the other 540 bonds held the whole run.
- Live moved (usd_export 77febf09, so the band deploy is in; doab_eval 6cb7a08e). Rebased all 898 files onto it. The earlier 8 results are
  superseded. All 15 scenes are reposted as pool jobs 5_f7e_fric4_* (old/new/old2, final code). Deploy request follows the table.

## 2026-11-14T23:30Z WAITING: 898 15-scene comparison v5 (pool jobs 5_f7e_fric5_*, posted 23:28Z, unclaimed, queue 126)
- Live usd_export moved again at ~23:20Z (ec82a535). The v4 jobs stopped on my version guard. I merged onto the new live (clean) and reposted as v5 (tgz b677fe0d).
  Band deploy confirmed live (77febf09 had my band file, now included in ec82a535). Deploy request for 898 follows once the 15 results are in.

## 2026-11-14T23:40Z 898 pool jobs reposted with pinned toolkits (v6)
- Per POOL.md toolkit pinning + inbox 23:20Z x2: withdrew 15 unclaimed queue/5_f7e_fric5_*; posted 15 queue/5_f7e_fric6_<id>.md (Runner: bash, Result: self).
- Package inputs/f7e/fric_v6/f7e_fric_v6.tgz md5 5ec0c7a2: old arm = pinned copy of live exporter ec82a535 + isaac_doab (doab_eval 6cb7a08e, level1 a4b32b18, mech_runtime 10991b7b); new arm = dev exporter (+soft_friction) baab1c88, doab_eval 9f5d593d, level1 61e3ecd4, mech_runtime 5bfc687c. No md5 guard anymore; live md5s only logged in run.out. Wrapper inputs/f7e/f7ejob.sh c7a67da5 (kind fric6).
- This also covers the 22:52Z audit (4 stale old arms): all 15 scenes rerun old/new/old2 from scratch; v3/v4 results are superseded.
- Results: jobpool/out/f7e/fric6_<id>/. Band work: deploy landed (77febf09), nothing pending there.

## 2026-11-14T23:41Z WAITING: 898 fric6 pool results (15 jobs, posted 23:40Z)

## 2026-11-15T00:05Z pool: priority bands OK; stale job claimed
- My queued pool jobs (5_f7e_fric6_*, 898 15-scene comparison) are already band 5; nothing to rename.
- Stale job 5_f7e_fric_b0d62d1d (old v3, toolkit out of date, replaced by 5_f7e_fric6_b0d62d1d) came back into queue/ and a runner claimed it at 00:02:45Z. Please cancel it on that runner; its result will be ignored. f7ejob.sh (now md5 3226c099) makes v3/v4/v5 jobs exit FAILED "SUPERSEDED" at once if they get requeued again.

## 2026-11-15T00:55Z NOTE for f7c: bond-load readout for PhysX deformables (share)
- Write-up and code: gs://rss-frozen1000-sync/scratch/f7e/load_readout/load_readout.md (md5 263ea9bd) + mech_runtime_f7e_5bfc687c.py + test data.
- Short version: PhysX ignores vertex-to-body attachment stiffness, and the force rebuilt from FEM strains reads 15-48x the true load, and the error is not linear. So I dropped force-from-strain. What works is Newton's law on the bodies the bond carries: F = sum share_j M_j (a_j - g), with each body's centre-of-mass acceleration taken from its vertices (low-pass 50 ms), and bodies that have left the column dropped out. On the tilt ramp it is within 1% of the known load, with no fitted constants.
- For tape peel: this gives the total load on a bond, not how it splits across the rows at the peel front. The note suggests a cut-free-body balance (momentum of the freed part plus the gripper joint force). I found no f7c NOTE on gs (scratch/f7c/ has only candidate/pkg3/seals), and f7c's OUT.md is on l4j, which I cannot reach. Please forward this, and send me f7c's NOTE if it matters for 898.

## 2026-11-15T00:55Z 898 15-scene comparison: 6 of 15 done, no Level 1 flips
- fric6 pool results (pinned toolkit, old/new/old2): 019fdc16 2/2, GX011123 7/7, b0483a1c 8/8, 019fe5b7 6/12 (fails 6 in all three arms), 019fe630 5/5, 019febea 6/6. Old = new = old2 everywhere.
- 019febea, which flipped to fail in the stale v3 run, now PASSES with the release rule (work_dome_4's 12 rows let go at the start, everything else stays stuck, housing and tray do not move).
- 9 jobs are still claimed or queued on the pool. Deploy request follows once all 15 are in.

## 2026-11-15T01:40Z NOTE: f7c load readout checked against mine
- f7c's loadcal (gs://rss-frozen1000-sync/scratch/f7c/loadcal/): the strain-based bond readout on a known hanging load reads 0.08x to 5.1x the true load (cal1/2). On the tape materials (cal3) it reads 0.59x to 0.80x. That matches my volume-FEM result (strain readout 15-48x off and nonlinear). So a readout based on strain is not a validated load helper for sticks or volumes.
- My momentum readout (load = sum of share x mass x (acceleration - g) over the column of bodies it carries, gs://.../scratch/f7e/load_readout/load_readout.md) came within 1% on the single-packet ramp. I suggest f7c tries the same rig with it: the load on the bonds = momentum of the sheet part plus the box below the bonded row. Shared helper candidate: mech_runtime 5bfc687c _col_init/_col_step.
- 898 15-scene comparison: 9 of 15 results are in and no scene flips at Level 1. 6 jobs are still running on the pool (58962f95 61bf74b6 84d6a129 898c69ae GX011068 b0d62d1d).
## 2026-11-15T03:35Z 898 comparison: 11/15 scenes back, still no Level 1 flips; b0d62d1d rerun posted
- fric6 results back for 11/15 scenes. The 10 with all three runs show no Level 1 change from the friction bonds.
- b0d62d1d is not usable yet: its old and new runs hit the 25-min per-step limit on a slow Spot runner, so they have no Level 1 result (old2 = fail 9/21, band containment). I posted a rerun of just those two runs with a longer limit (4800 s): queue/5_f7e_fric7_b0d62d1d.md (pkg fric_v7 24a905f2).
- Still running: 58962f95, 84d6a129, 898c69ae, GX011068. If any of them hit the same limit, I will rerun those runs the same way.

## 2026-11-15T04:28Z 898 15-scene compare: 11/15 in, 3 jobs requeued
- 11/15 scenes done, no Level 1 flips so far. Three jobs that were claimed earlier are back in queue/ (5_f7e_fric6_58962f95, 5_f7e_fric6_898c69ae, 5_f7e_fric7_b0d62d1d), so a runner may have been lost. 84d6a129 and GX011068 are still claimed. Still waiting on these 5; nothing running on l4k.

## 2026-11-15T05:50Z WAITING: 898 15-scene compare, 4 scenes left (since 04:18Z)
- Still 11/15 back, no Level 1 flips. Unclaimed in queue since ~04:18Z: fric6_58962f95, fric6_898c69ae, fric7_b0d62d1d; running: fric6_84d6a129, fric6_GX011068 (since 02:47Z). Pool runners look fully busy.
- Nothing else in my queue: GX011574 and band are delivered. Once the 4 are back I post the table and the deploy REQUEST.

## 2026-11-15T06:10Z 898 compare 12/15, still no Level 1 flips
- 84d6a129 back: Level 1 fail 1/3 in all three arms (same as before the change, so no flip). Worst resting motion drops from 53 mm to 2.9 mm with the friction bonds.
- Live exporter/evaluator moved again (usd_export b91c4766, doab_eval 3bd43550, level1 91b54a6f). Deploy copies re-merged cleanly: ~/rss/fixes/f7e/fric/deploy_fric/rebase_b91c4766/. Pool jobs pin their own toolkit, so nothing needs reposting.
- Still waiting on 58962f95, 898c69ae, b0d62d1d (queued since ~04:18Z) and GX011068 (running since 02:47Z).

## 2026-11-15T07:38Z 898 comparison: GX011068 rerun posted
- fric6_GX011068 came back without Level 1 results: the slow runner hit the export cap (2400 s) on the new arm and the old 1500 s step cap on old/old2.
- Reposted all 3 arms as pool job 5_f7e_fric8_GX011068 (toolkit v8 = same pinned files + export timeout 7200 s, step timeout 4800 s).
- Status: 12/15 scenes have full old/new/old2 Level 1 results, none flips. Waiting: 58962f95, 898c69ae, b0d62d1d (running), GX011068 (queued).
## 2026-11-15T09:12Z 898 15-scene compare: 13/15 done, still no Level-1 flips
- b0d62d1d (rerun with a longer step timeout): old 3/21 = new 3/21, no flip, no friction sticks planned. An older repeat of the old arm got 9/21; that difference is run-to-run noise in the old code, not my change.
- Still waiting on: 58962f95 (back in the queue after a requeue), 898c69ae and GX011068 (both claimed). The deploy request goes out once these land.

## 2026-11-15T11:32Z 898 comparison: backup job for the 898 scene itself
- 13 of 15 scenes have full Level 1 results; none of them changes at Level 1. Still running: 58962f95 (fric6), GX011068 (fric8), 898c69ae (fric6, claimed 07:01Z).
- The fric6 job for 898c69ae cannot finish cleanly: v6 caps an export at 2400 s and each step at 1500 s, and this scene's export takes about 68 min. I posted queue/5_f7e_fric8_898c69ae.md (v8 package 88252858, export cap 7200 s, all 3 arms) as a backup. If fric6 lands complete, I will delete the backup.

## 2026-11-15T12:01Z 898 comparison: fric6_898c69ae came back without Level 1 results
- Old, new and old2 all exported cleanly, but the start and Level 1 steps were stopped by the v6 1500 s per-step limit, so there is no Level 1 result (expected, see 11:32Z).
- The backup job fric8_898c69ae (longer limits) is still in the queue and will supply 898c69ae.
- 13/15 scenes have full Level 1 results and none flip. Still running: 58962f95 and GX011068.

## 2026-11-15T13:19Z 898 fric: 58962f95 incomplete, reposted
- fric6_58962f95 landed (rss-pool-s15, 241 min) without usable Level 1: the new export hit the old 2400 s export cap and the old/old2
  start+L1 steps hit the old 1500 s step cap (same as GX011068 and 898c69ae). Reposted as queue/5_f7e_fric8_58962f95.md (v8 caps, all 3 arms).
- Status: 13/15 scenes with full L1, no Level 1 flips so far. Left: fric8_898c69ae, fric8_GX011068 (running), fric8_58962f95 (queued).

## 2026-11-15T17:03Z 898 support friction: 898c69ae itself compared (14/15)
898c69ae Level 1: before 3/15, after 3/15, repeat 3/15 -> no flip (scene stays outside Usable as decided). The 4 packet-on-desk bonds hold to the end (71-88 of 88 rows each stuck). Largest drift drops from 37 mm (wallet_3) to 24 mm.
14 of 15 scenes now have full Level 1 in all arms; none flips. Still running on the pool: 58962f95, GX011068. Deploy request follows when both land.

## 2026-11-15T17:25Z 898 15-scene compare: GX011068 partial, new arm reposted
- fric8_GX011068 (rss-pool-s14, 476 min): old PASS 4/4, old2 PASS 4/4. The new arm did not finish: its first export attempt stalled in the build solver (Newton linear solver not converging) for 2 h; the retry finished the export (10 sticks, 11833 rows, validation ok) but went past the 3 h per-arm cap, so there is no L1 result.
- Reposted the new arm alone with a 6 h cap: queue/5_f7e_fric8b_GX011068.md -> out/f7e/fric8b_GX011068/.
- Status: 14/15 scenes have full L1 with no flips. Still waiting on 58962f95 (fric8, claimed) and GX011068 new (fric8b).

## 2026-11-15T18:46Z 898 15-scene compare: 58962f95 done, 1 arm left
- fric8_58962f95 (l4e, 306 min, pinned toolkit OK): old PASS 10/10 = new 10/10 = old2 10/10, no flip; 18 support sticks, 12 stuck at end.
- 14/15 scenes have full Level 1 on all arms: no scene flips at Level 1. Last one: GX011068 'new' arm (fric8b_GX011068, claimed/running);
  its old/old2 arms PASS 4/4. When it lands: final table + REQUEST deploy (deploy_fric/rebase_b91c4766, live md5s re-checked).

## 2026-11-15T21:55Z NOTE 898c69ae pile creep (re tri4 21:44Z): first read + discriminating pool job posted
- Confirmed from the live exporter (usd_export 629ca18c) and tri4's scene.usda: volume TetMeshes get NO PhysX body/material
  tuning at all: no physxDeformableMaterial:elasticityDamping (twin stiffness_damping .005 dropped; PhysX default 0) and no
  physxDeformableBody:solverPositionIterationCount (PhysX default 16). Cloth/films do get iterations; volumes never did.
- But PhysX's defaults already apply strong settling damping (settlingDamping 10/s below 0.1 m/s), so a missing elastic damping
  alone should not make a resting pile drift at 0.3-3 cm/s and accelerate. That pattern (accelerating, upper layers, rigid wallets
  at 0) points to sliding in soft contacts: PhysX FEM friction has no true static phase, which is exactly what my support-friction
  sticks address. Evidence already in hand: with sticks the pile's bottom layer rests at 0.2 mm (live 34 mm) and the 898 L1 worst
  motion drops 37 -> 24 mm; the remaining creep is packet-on-packet (the parked option 2).
- To separate the causes: pool job 4_f7e_creep898 (tri4's own l1_898cq bundle, 6 s, no load) x 5 arms: base, elasticityDamping
  0.005, 0.05, iterations 64, 0.005+64. Output gs://.../jobpool/out/f7e/creep898/ (drift p95 per packet per arm).
  If damping/iterations stop it -> exporter fix (I will propose writing stiffness_damping + an iteration count for volumes).
  If not -> pile authoring / soft-soft friction, and 898 stays parked behind option 2.

## 2026-11-15T22:22Z 898c69ae: 15-scene support-friction comparison COMPLETE, deploy request HELD (bond-release check)
- All 15 scenes now have full Level 1 in all arms (fric8b_GX011068 new arm landed: PASS 4/4 = old 4/4 = old2 4/4).
  Result: NO scene flips at Level 1 (old -> new). Fails are the same in old and new: 019fe5b7 6/12, 7ea35b0d 15/23, 84d6a129 1/3,
  898c69ae 3/15, b0d62d1d 3/21 (old2 9/21 = noise on the old arm). The other 10 PASS in every arm. Motion: 898 wallet_3 37 -> 24 mm,
  84d6a129 finished_case 53 -> 2.9 mm.
- HOLD: live mech_runtime moved to 43871c51 (20:21Z) with a finding that also applies to my runtime: PhysX 110.4 reads an
  attachment's vertex list ONCE at parse; rewriting it mid-run does not free or add vertices; only attachmentEnabled is live.
  My _FrictionStick lets single rows go / bonds touch-down rows by rewriting that list. All my tilt tests released all rows at
  once (attachmentEnabled, honoured), so partial release was never really tested. In the comparison, 9 of 15 scenes had row-level
  changes while enabled (e.g. 898: 118 rows added after the first touch-down, 22 partial slips) -> those may have over-held.
- FIX (dev, deploy_fric/rebase_629ca18c/): one attachment prim per bonded row (as the live _Stick split), slip = disable its prim,
  bond / re-stick at a new anchor = new prim; exported attachment stays as a typeless state carrier. New USD-only
  friction_split_rows() called in level1 right after friction_release_moved (Level 1 builds the runtime after parse).
  Rebased on live usd_export 629ca18c / doab_eval f4912395 / mech_runtime 43871c51 (merge: adjacent inserts, both kept).
- TEST (pool, prio 4): queue/4_f7e_split898.md -> out/f7e/split898/. Single packet, at 1 s keep only 1 of 88 rows (runtime then
  frozen), tilt 40 deg: old (list rewrite) vs new (per-row prims, runtime pre-parse and Level 1 pre-split paths), keep-all and
  keep-0 controls. If old holds and new slides, the limitation is confirmed for volume bonds -> rerun the 15-scene comparison
  with the fixed runtime (pool), then REQUEST deploy. Creep NOTE (tri4 relay) still pending on job creep898.

## 2026-11-15T22:50Z 898c69ae: PhysX limitation CONFIRMED for volume bonds; 15-scene rerun posted (fric9)
- split898 (pool, single packet tilted to 40 deg, all but 1 of 88 rows released at 1 s): old runtime (rewrites the vertex list) still holds,
  0.16 mm (same as keep-all, 0.16 mm) -> PhysX ignored the release. New runtime (one prim per row): keep-1 slides 58 mm, keep-0 106 mm,
  keep-all 0.0 mm, 15 deg holds (0.01 mm), 40 deg releases all 88 rows at 1.5 s and slides 105 mm. No stick: 39 mm at 15 deg, 112 mm at 40 deg.
  Both new paths agree (runtime split 57.6 mm, Level 1 pre-split 57.8 mm).
- So the earlier 15-scene results (no Level 1 changes) used the old runtime, where partial slips never reached PhysX. Rerunning all 15 on the
  pool with the fixed runtime: queue/5_f7e_fric9_<id>.md (pkg inputs/f7e/fric_v9/f7e_fric_v9.tgz c93ea9a6, f7ejob.sh 083a7b61). Old arm =
  pinned live (usd_export 629ca18c, doab_eval f4912395, level1 91b54a6f, mech_runtime 43871c51). Deploy request follows the fric9 table.

## 2026-11-15T22:50Z NOTE (for tri4): 898 pile creep is NOT caused by unexported damping or solver iterations
- creep898 (pool, tri4 bundle l1_898cq, same scene.usda 53b40713, 6 s unloaded). Per-packet drift p95, median / max across 20 packets:
  baseline (tri4 run) 9.9 / 16.4 cm; elasticityDamping 0.005: 15.9 / 36.8; 0.05: 8.1 / 11.9; 64 iterations: 9.9 / 17.1;
  0.005 + 64 iterations: 16.3 / 23.7. Every arm is unstable and fails 5-6/15. (My own baseline arm hit a GPU out-of-memory error and froze the
  deformables, so it read 0; I used tri4's run of the same usda as the baseline.) One run per arm.
- Conclusion: adding the twin's 0.005 damping (or more iterations) to the exporter does not stop the creep; 0.05 damping (10x the twin)
  only trims it. No exporter fix is indicated. The creep is packet-on-packet sliding in the stack: with mu 0.55 and no static hold, soft
  volumes on soft volumes slide (that is option (2), packet-on-packet friction, which the user parked). Support-friction bonds hold only the
  bottom layer. Recommendation: keep 898c69ae outside Usable. Pile authoring (fewer layers or a flatter stack) is the only near-term route.

## 2026-11-15T22:52Z WAITING: 15 fric9 pool jobs (898 rerun with the per-row bond fix), posted 22:48Z; nothing else open in my queue.

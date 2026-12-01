# fixer 3e state (2026-11-14 ~05:55Z): bag scenes 45867f5c, 6899141a, 00be8c5b. Nothing staged, nothing ACCEPTED.

VM: rss-fix-l4g, ~/rss/fixes3d/<sid>/. None of my jobs are running. The evaluator was not touched (Release N: doab_eval 7bc4ab57, level1 9df9422c).

## Tools (copies in scratchpad/fixer3d/3e/; on l4g in ~/rss/fixes3d/)
- **make_pillow2.py**: make_pillow.py plus:
  - `mouth` = mid (default, the 00be8c5b formula ZMID+(z-zm)), floor, or drape;
  - `film_floor`, per-bag `ctr_world`, `yaw_deg`, `case_pose_q`, and per-side `a`.
- **pbd_relax.py**: position-based relaxation of a goal mesh against the bag's REST edge lengths, with the case box, floor, bin bounds and layer gap as obstacles. Optional stretch-only edges.
- **settle_iter.py**: fixed-point step. The last frame of an L1 run becomes the next goal; film inside the case hull is projected out; cases and rings take their settled poses. Optional `lift_case`.
- **diag3e/level1_dump.py**: a PRIVATE copy of level1 9df9422c that also saves per-sample bag points and rigid poses to dump3e.npz. Diagnostics only, never for verdicts.
  - Run it with `diag3e/d1.sh SID GOALDIR TAG ["--sample-dt 0.01"]`.
  - Analyse with diag3e/dd.py and diag3e/pl.py (side-view plots) and diag3e/strain.py (edge strain against the rest shape).

## Key findings
1. **The analytic pillow is not length-preserving.** It maps each axis separately with f=min(fu,fv), so edges at seams and corners stretch up to +22% (g8) or +48% (g3, floor mouth). Lowering the mouth by blending stretches the top layer, which is why 3d's floor-mouth goals ejected cases. The films are FEM surfaces (E=2.2e8, t=0.12 mm) and resist in-plane stretch and compression alike, so any strain snaps within one 4 ms step.
2. **Bend stiffness differs about 1500x between scenes.**
   - 45867f5c and 00be8c5b: about 1.5e7, a stiff sheet.
   - 6899141a: about 1.0e4, floppy.
3. **Two goal-geometry bugs are fixed in my cfgs:**
   - Ring clearance. ring_dz 2.1 mm let the 45867f5c ring overlap the 1.2 mm case floor; it is now 2.8-3.2. The 6899141a floor is 3 mm and the ring half-height 0.9, so ring_dz is 4.2 (the prior goal had 3.8, which overlaps).
   - 6899141a make_goal2 had a ramp shorter than H (10.5 < 11.1 mm), so hz was 0 and the film was stretched.

## 45867f5c (live 12/15): no fix found
- **g4 (mid mouth, 3d's g3 cfg):** 8-9/15. The cases are launched upward at 0.5-0.7 m/s from about t=0.03 s, after the case sinks onto the bottom film and the film is pushed about 0.7 mm into the 4 mm static left_bin floor slab. In g3 the film went under the case within one step.
- **Variants tried, all exploding (7-10/15):**
  - g5: ring 2.8;
  - g6 and g8-g10: film 0.5 mm over the floor, case 1-1.5 mm over the film, top gap 2.5-3.5;
  - g7: drape mouth;
  - g11: pbd_relax with bilateral edges (p95 strain 1.9%).
- **Not tried:** a goal with smooth large-radius bends for the stiff film, or a settle iteration from a calm run (g3 is the calmest: bags keep their shape, but the cases end up on top).

## 6899141a (not run before): stable, 19/22
- **Layout tweak (in cfg "why"):** the bags are turned 90 deg, mouth to +y, and laid on the free strip x -0.392..-0.306 of output_bin at y -0.145, -0.02 and 0.105. In the prior layout the bags overlapped the right wall and the stock bags. Cases have yaw 180 deg, so the lid tab points to the sewn end.
- **Every run is stable,** with no joint breaks and bag drift p95 below 2.5 mm:
  - g1 (mid-mouth pillow): 19/22, stable=true.
  - g1s1 (settle iteration from g1): bag_1 has 0 film points inside and its case-in-bag reads 1.0 at the end, but drops to 0 in one hold-window sample.
- **The only failing checks are case_k in bag_k,** because film points are inside the case.
  - Top film: in g2/g3 it falls through the lid into the case within the first 4 ms step. g2 is bilateral relax: 43-94 points inside. g3 is stretch-only relax: 138-188 inside, because compressed FEM triangles snap.
  - Bottom film: in g1s2 a crease rises about 2.5 mm into the 3 mm case floor plate (10 points inside).
- **No fix yet:** lifting the case onto the crease (g1s3) made it worse.
- **Next to try:** settle iterations with only the in-hull points pushed out by less than 1 mm. Or a wider v-pocket: the 80 mm bag over a 52 mm case with 3 mm walls is taut, at 77.6 of 80 mm needed.

## 00be8c5b (added by the coordinator): 15/15, still unstable on drift
- **Original goal (r2n):** 15/15 and nothing over 20 mm, but the bag_3 shape drifts with p95 22-30 mm against a 20 mm limit, and strips move 22-28 mm. bag_3 keeps creeping between t=1 and 2 s, with case_3's lid tilting up about 11 mm.
- **Settle iteration from that run:**
  - g2s1: 15/15, 0 inside, no breaks, nothing moved. Drift p95: bag_1 2.6, bag_2 **20.4**, bag_3 17.4 mm. Fails only on drift, 0.4 mm over the limit, in a single run.
  - g2s2: the system does not converge. The cases yaw and tilt a little more each round (up to about 25 deg) and drift p95 reaches 25 mm. The packages creep and never come to rest.
- **Next to try:** run g2s1 3 times to see its spread, and settle from a longer sim (more than 2 s) so the creep has ended.

## Not done
- No staging, no FIX.md, no status-CSV rows and no ACCEPTED, because nothing passes.
- The fix-queue claim rows are appended (fixer3e). A handback row is appended too.

## Round 2 (coordinator, about 06:00-06:20Z): still nothing staged
### 00be8c5b: unstable in 3 of 3 runs, not staged
- **g2s1 run 3 times** with the official l1x3 (tag r3e_g2s1): 15/15 checks, 0 film points inside, no breaks and nothing moved over 20 mm in every run. stable=false in all 3, on the bag drift limit (p95 under 20 mm):

  | run | bag_2 drift p95 (mm) | bag_3 drift p95 (mm) |
  |---|---|---|
  | l1_1 | 30.3 | 17.6 |
  | l1_2 | 21.0 | 22.5 |
  | l1_3 | 20.5 | 19.6 |

- **6 s sims** (diag3e_g2L from the original goal, diag3e_g2s1L from g2s1) show the system has no rest state to settle into:
  - bag_2 chatters by plus or minus 5 mm and never stops;
  - case_3 keeps tipping, with its lid +18 mm by 6 s and the bag_seal_3 strips climbing 28 mm;
  - drift p95 over the longer window is 15/23/40 and 13/24/36 mm (bag_1/2/3).
- A settle step from a longer sim therefore can't converge. The next idea is to stop case_3 tipping: the mouth-side strips lever the hinge side up.

### 45867f5c: bag too tight for the case (decision)
- The packer (fixes1c/isaac_pack_new.py 3d017466) was run with cases at the pocket centres, drape 3 s and release_settle. Output is in pk1/, and the gate FAILED.
- The packer measures the bag interior as 77 x 59 mm. Across the bag, the 42 x 11.8 mm case needs a 53.8 mm half-perimeter before any film clearance, so only a few mm of slack remain.
- The packer had to use its "lifted" tent: max edge stretch 7.5% after its own relaxation, 208% before.
- While the cases were held, the film settled to under 1 mm/s. On release the cases moved at 0.3-0.5 m/s, and the gate found 10 film points inside case_2 and case_3.
- With an inextensible FEM film this tight, I found no strain-free goal that holds.
- Options are a scene/asset change (bag or case size, through the exporter owner) or a coordinator decision.

### 6899141a: parked as "blocked: soft-vs-rigid penetration (f7c)"
- g1t1, a settle iteration from g1s1 pushing film out by 0.5 mm: stable, 19/22. Film points inside cases 2/9/112. Only case-in-bag fails.
- The g1s1/g1s2 data went to fixer 7c (acc7180e2814719e6).
- This fit is also tight: a 52 x 15.3 mm case (67.3 mm half-perimeter) in an 80 mm-wide bag.

## Round 3 (coordinator, about 06:40Z): all three parked on f7c, nothing staged
### 45867f5c: parked as "blocked: film fidelity/contact (f7c)"
- **Capacity check against the clip.** Close-ups of t033 and t053 are in scratchpad/fixer3d/3e/clip45/c33.jpg and c53_bin.jpg. Using the 42 mm case as the scale, the real bag is roughly 1.5 times the case wide and holds it snugly. It does not clearly fit with more slack than the twin, so I made no bag change and sent nothing to the film agent.
- **Finding sent to 7c:** the twin REPORT designs the film at 5 MPa effective modulus with a 1.5 mm contact radius. The Isaac export has E = 2.22e8 (about 44 times stiffer), bend stiffness about 1.5e7, and contact 2 mm / rest 0.5 mm.

### 00be8c5b: parked as "blocked: film fidelity/contact (f7c)"
- **Targeted attempt (g2y):** the original goal with case_3 and ring_3 yawed 180°, so the hinge points away from the mouth.
- **Result, 3 official runs:** 14/15, 10/15 and 11/15, with case_3 ejected (bag_3 drift 110-360 mm, joint breaks in 2 runs).
- **Not tried:** seating case_3 deeper.
- **Still open from round 2:** bag_2 chatters by ±5 mm and case_3 tips over 6 s.

### 6899141a: stays "blocked: soft-vs-rigid penetration (f7c)" (round 2)

All numbers have gone to fixer 7c (acc7180e2814719e6). Fix-queue rows are appended. None of my jobs is running on l4g.

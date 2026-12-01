# Fixer 7e state (2026-11-14 ~08:40Z). Exporter/library dev; dev copies only; fixer 1zb (a8ad70a3162e5dbd5) deploys.
Mirror of all my laptop files on l4k: ~/rss/fixes/f7e/laptop_fx7e/ (= laptop scratchpad/fx7e/), and this file at
l4k ~/rss/fixes/f7e/STATE_7e.md. ssh: rss-fix-<vm>.asia-southeast1-c.domino-514406 (scratchpad/vm.sh l4k '<cmd>').
Machines: l4k and l4j only, <=2 jobs each, load < 1.2x cores. NOT l4i (gates). Kill by PID only.
LESSON: a `for p in $(ps|grep PATTERN)` kill over ssh matched my own ssh command line (killed my own shell). Kill
explicit PIDs only, taken from a separate ps call.
Contacts: coordinator = SendMessage "main". 1zb a8ad70a3162e5dbd5. 7c acc7180e2814719e6 (film), 7d ab91cebcb19758eab
(volume bind pose, its diff in _volume_deformable must be kept), fixer 6b a7e34e100003c6a3b (owns 8b05/GX011574 rows).

## 1. GX011574 (MPM pins in a FREE hollow tray): FIXED in dev, comparison RUNNING -> hand to 1zb
- 1s's probe (l4g f1s/tray) was wrong: it omitted the walls of the box below, so the tray fell 77 mm.
  Faithful column probe: l4j ~/rss/fixes/f7e/tray/tray_scene3.py (3 static slab boxes, free tray at .273, 45,240 pins).
- DEFECT: heap in a free tray sinks/compacts onto the floor at 3.7 mm/s (= W dt^2/(1000 m) per 60 Hz step).
  4 s: 21,890 of 45,240 pins within 2 mm of the floor; mean height 10.3 mm below the same tray static. The shipped export
  has metal_pins at z 0.196-0.227 (below the tray floor .287, in the box under it).
- ROOT CAUSE (robosimstudio/engines/newton/mpm.py, SolverMPM): Newton's proxy coupler in "staggered" mode (the
  arrangements') zeroes coupling_forces BEFORE coupling_rewind_proxy_body, and the rewind spans the coupled substep dt
  (1/16 of the MPM step). So the MPM re-applies the grains' impulse to a proxy the rigid solver already held still
  -> the collider moves down inside every MPM step, the pose snaps back, grains keep the displacement.
  Confirmed: mass_scale 1e6 removes it (rate ~1/scale).
- FIX: SolverMPM overrides coupling_rewind_proxy_body (records the proxy map only) and, on the call where it really
  steps, rewinds each proxied body by its HELD harvested wrench over step_dt (own kernel _rewind_proxy_bodies).
  RSS_MPM_PROXY_REWIND=0 restores Newton's behaviour. Self-contained in mpm.py (couplers.py unchanged; the earlier
  couplers attempt is OBSOLETE, it rewound by the substep dt only and did nothing).
  - live mpm.py md5 6d2979f0bbeae974cdc83f4ccc86d57b -> dev 9382deb7250b54455395fea7a5c693e9
  - diff: laptop_fx7e/mpm_proxy_rewind.diff ; dev file laptop_fx7e/lib/eng/mpm.py ; on VMs ~/rss/fixes/f7e/py/robosimstudio
    (full private copy of the robosimstudio package, only mpm.py differs; py/assets -> symlink to repo assets).
    Deploy target: ~/rss/robosimstudio/robosimstudio/engines/newton/mpm.py (owner 1zb).
- TEST (failing then passing): l4j ~/rss/fixes/f7e/tray/test_free_tray_heap.py (+ tray_probe2.py, tray_scene3.py,
  tray_geometry.py, assets/). Runs free and static, 240 steps; PASS if free mean-height loss - static <= 1.5 mm.
  live: FAIL excess 10.34 mm (free 19.91, static 9.57; 21,884 near floor). dev: PASS excess 0.62 (free 9.40, static
  8.78). Outputs tray/test_live.out, tray/test_fix.out. Note: the dev library also changes the STATIC case a little
  (static loss 9.57 -> 8.78 mm, near-floor 2,734 -> 121): even the "static" probe has a proxy (maps=1); less compaction.
- COMPARISON RUNNING (all 12 MPM twins in the bucket set; list ~/rss/fixes/f7e/mpm_list.txt):
  l4j PID 2628329 `mcmp_lane.sh .../mpm_lane_j.txt`, l4k PID 3234042 `mcmp_lane.sh .../mpm_lane_k.txt`.
  Per scene ~/rss/fixes/f7e/mcmp/<sid>/{live,fix}.json (+ .log), probe ~/rss/fixes/f7e/tray/mpm_cmp_probe.py
  (build twin incl. settle, +120 steps; per MPM body mean/p1/p99 z at build and end, free-body drift).
  Progress: lane output ~/rss/fixes/f7e/mcmp_{j,k}.out ("<sid> live|fix rc=N", then LISTDONE).
  If a run has rc=1 with "Failed to create volume" (GPU memory) just rerun the lane: it skips scenes with json present.
  Builds take 1.5-25 min each (GX011574 ~25 min).
- NEXT: when both lanes say LISTDONE: compare live vs fix per scene: heap mean-z change and p1 at build (heap in its
  container?), free container drift, finite. Expect: free containers (GX011574 wooden_box, 01a8c42d rice mug, ...)
  better; static/no-proxy scenes ~same. Then:
  1. send 1zb: diff + base md5 + test + comparison table (and note for evaluator: re-export GX011574 after deploy);
  2. GX011574 then needs re-export + L1 with grain-L1 goal (a14f22e5519c4ca8a goals/GX011574/pins_in_bowl.json,
     regenerate with ~/rss/grainl1/tk/gen_goal.py if point count/order changes); tell fixer 6b a7e34e100003c6a3b;
  3. user summary to coordinator, e.g.: "Grains and liquids now stay put in containers a robot can pick up. Before,
     the simulator double-counted the weight of a heap on a free tray, so the pins slowly sank into and packed onto
     the tray floor (10 mm in 4 s) and, in GX011574's build, ended up in the box below. The fix makes a free tray hold
     its heap exactly like a fixed one (within 0.6 mm). Checked on all 12 grain/liquid scenes."

## 2. 898c69ae (20 soft packets in a brick-bonded pile): PhysX capability gap. Coordinator taking (b) vs (d) to the user.
- Probe l4k ~/rss/fixes/f7e/soft_stack_probe.py on s898/isaac/scene.usda (packets only, --only), outputs out_<tag>.log /
  <tag>.json. One packet or a 2-stack rests; the 20-pile drifts as a block (bottom layer 25-60 mm in 3 s on desk mu=1),
  top drops 15-19 mm, soft-soft penetration 0 -> 3.5 mm.
- Tilt test (2 packets, gravity 15 deg < 28.8 deg friction angle): top slides 8.4 mm/s; 5 deg 2.7 mm/s; mu 0.55/1/3:
  8.4/8.4/7.7 mm/s -> PhysX soft-soft contact has no static friction (slip ~ load, independent of mu).
- No effect / worse: iterations 64 (pile no better), 255 (collapse 113 mm), hz 2000, rest/contact offset 0.5/2 mm,
  settlingDamping 100/1000, E 1e7 (diagnostic only: stops bottom slide, still drops 10 mm). 7d bind pose irrelevant
  (rest ratios 0.996-1.010).
- (a) REMESH tried (coordinator's order): remesh_packets.py (trilinear 2x refinement of exported start+rest, 1,575 verts
  / 6,720 tets per packet, volume within 1e-4): WORSE (top drop 85 mm, tilt 32 deg, 2-stack 15 deg slide 74 mm/2 s).
  scene files l4k s898/isaac/scene_fine2.usda, scene_local.usda, scene_local_fine2.usda.
- Soft-inset gap fix (dev, NOT for deploy: small gain, would touch 15 scenes): soft_inset.inset_local moves only
  vertices inside / nearer than clear to a neighbour, rest displaced alike (unstrained). Unit test
  laptop_fx7e/inset/test_inset_local.py PASS (shrink: 0.70 mm lift/drop of free faces; local: 0). On 898: first-0.25 s
  drop 9.5 -> 6.9 mm, pile still collapses (toppled at t=2 s). Diffs laptop_fx7e/{soft_inset_local,usd_export_inset_local}.diff
  (soft_inset.py live 04561daa -> a7679cb6; usd_export b55b3531 -> a9173d86). reinset_usd.py redoes the inset on a USD.
- (b) PROPOSAL sent to coordinator (verbatim essentials): Coulomb static-friction stick for volume deformables in resting
  contact. At export, per pair of volume deformables in resting contact (and each on its rigid support), one
  OmniPhysicsVtxTetAttachment (soft-soft) / VtxXformAttachment (soft-rigid) over the upper body's contact vertices
  (within ~1 mm of the other's surface), plus an rss "stick" descriptor run by mech_runtime _Stick (as tape->stick).
  Bond = stiffness hold, releases when tangential load > mu_s * N_i (mu_s = twin friction, pair-combined as RSS; N_i =
  vertex share of the as-built normal load, computed at export from the stack), releases on normal pull-off (no
  adhesion), restick=True after slip-and-rest. Not a weld: every bond lets go at mu*N, which is RSS's contact law; it
  adds only the static friction PhysX lacks. Affected (15, 7d census l4k ~/rss/fx7d/census): b0d62d1d, GX011068,
  019febea s3, 58962f95, 019fe5b7 s3, 61bf74b6, 7ea35b0d, 84d6a129, GX011123, 898c69ae, 019fe630 s6, GX014850,
  b0483a1c, 019fdc16 s1, c57ac700. Work ~half a day: exporter ~150 lines + mech_runtime vtx-tet _Stick variant (gated
  file) + tests (15 deg tilt holds, > 28.8 deg slides; 898 pile < 2 mm/s) + 15-scene compare. (d) = park.
- WAIT for the coordinator's (b)/(d) decision before building (b).

## 3. BAND pre-strain (approved fidelity fix; 7b prototype) -- STARTED
- 7b prototype rebased onto live usd_export b55b3531 -> laptop_fx7e/band/usd_export.py md5 963b097b (diff
  band_on_b55b.diff, 106 lines; 4 hunks applied cleanly: _cable_joint stretch drive on transZ, _rod_natural_lengths,
  _entity_of, rod_prestrained_joints count). Reviewed: k = EA/span_free, target = -(span_now - span_free) -> force EA*strain.
- Proto package l4j ~/rss/fixes/f7e/band/bandproto/rss_isaac_export (live dir + that usd_export.py), FIX_PYPATH=.../bandproto.
- RUNNING l4j PID 2637259 `band_s1s.sh` (log ~/rss/fixes/f7e/band/band_s1s.out, BANDDONE at the end): for the 1s staged
  rigid-card twin (f7e/band/band/s1s/twin) and the shipped 8b05 twin (pulled to cmp_shipped/<sid>/src, goal.json):
  old vs new re-export via fixv.py (copy at f7e/band/fixv.py) -> f7e/band/cmp_{s1s,shipped}/<sid>/{old,new}/ (+ .out).
  Check: s1s end-card slide (was 30.04 mm with old) gone with new; shipped 8b05 L1 not worse; manifest
  counts.rod_prestrained_joints > 0 only for the band.
- NEXT: conditions (7b log): other rods byte-identical (diff old/new scene.usda outside the band), k/target only from
  EA and stress_free; compare band family (f7e/band/band_family.txt, 35) + 8752272, e1461cff, 347354e9 (old vs new
  re-export + L1, like 7b's band_lane.sh on l4g f7b); nothing worse -> diff to 1zb, notify 6b for 8b05e381.
- After band: cloth self-collision (04e8f42b, dde3410a) from 7b's backlog.

## md5 summary
- live: usd_export b55b3531, soft_inset 04561daa, isaac_check 0d921c9d, roundtrip 3f7e7c80, mpm.py 6d2979f0, couplers efa8b6b3.
- dev: mpm.py 9382deb7 (GX fix), band usd_export 963b097b, inset usd_export a9173d86 + soft_inset a7679cb6 (not for deploy).

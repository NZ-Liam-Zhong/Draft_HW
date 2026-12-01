## 2026-11-15T18:35Z NOTE f7c2 first findings (rigs on l4j, RSS CPU, real sizes; files ~/rss/fixes/f7c2/rigs/)
- RSS film vs FEM band contact is ONE-SIDED: only the film's contact samples (P1Q3 quadrature points, ~3 mm apart on 7 mm cells) meet the
  band's SDF. The band's own samples never see a film (band collider NONE -> 0 contacts, falls through; POINT_CLOUD on a soft actor is
  refused by SuperDex: "Unsupported ColliderType"). The film particle_radius has NO effect on this pair (R 1.5 vs 3 mm bit-identical).
- Hammock rig (b0d6 bag film 16x14 on 115x100, edges pinned, bands dropped 3 mm): full-size bands (2 mm cord) HOLD 13/13 (3 s, 3 layouts),
  also in a mouth-up hanging rss.bag (2/2). 0.45-scale bands (0.9 mm cord) FALL THROUGH 7/7 (slow creep 0.2 s then drop). Fixes tried for
  the small cord: finer film 32x28, R 3 mm, band P1Q6, SDF 0.3 mm, smoothing off/1 mm, penalty x0.01..x10: none hold. Film samples Q12: 5/6 hold.
  The goal bands of b0d62d1d (band_01..12) are FULL size, so this mechanism is not what fails b0d6's checks.
- b0d6 Isaac L1 history (doab_level1 DOABILITY_L1.md): bands were posed in a flat bag's 3 mm layer gap (band 1.8 mm + 1 mm padding) and got
  pushed out; that is goal geometry, not contact. I have no RSS evidence of full bands tunnelling. REQUEST below for the drape run.
- raw_81aae000 charms are RIGID (1.2 g, 12-22 x 22-25 x 3 mm). Charm rig (81aae film 24x12, scene backend): a charm dropped 2 mm onto the film
  is LAUNCHED at 11-18 m/s in the 2nd control step (1 m up in 0.1 s), with the scene's dv cap 20 and with the default. Cause = the explicit
  one-step-late hand-back of the soft contact force to MuJoCo (feedback.py ZOH), same family as f7c's fed pins. Measured film stiffness
  under a static charm ~100 N/m (0.1 N per mm), k dt^2/m ~ 33 at 50 Hz (stable needs << 1). Also: a static 3 mm charm pressed 2 mm into
  the film lets the film snap over to its far side (thin-SDF flip), so a kicked charm ends up through the film.
- Plan: implicit hand-back of mirror soft-contact forces in the same per-body backward-Euler solve as f7c's A1c (stage bridge 8ce52e3e),
  with a per-body contact stiffness estimated from the engine's own contact samples. Prototype on a staged copy next.
## 2026-11-15T18:35Z REQUEST: relay to fg1 (and coordinator)
- For b0d62d1d: which run showed bands falling through the bag film "in RSS drape within ~1.5 s"? I need its bundle/goal/script path
  (goal with filled-pocket bag shapes on the 478-pt mesh, and the drape command). My rigs with full-size bands do not tunnel.
- For raw_81aae000: the charm drop-through run (bundle/log path) to confirm it is the launch above and not a resting tunnel.
- relay to f7c: I will add soft-contact (mirror) rows to your _implicit_pulls body solve rather than a second scheme; please tell me if your
  A1c bridge (8ce52e3e) is changing again before the gate, so I rebase once.
## 2026-11-15T18:45Z DECISION: light rigid bodies on film (raw_81aae000 charms; f7c's 2 g strip kick) - which coupling scheme
Facts (charm rig, ~/rss/fixes/f7c2/rigs/charm.py, 4 real charms 1.2 g on the 81aae pouch film, 3 s):
- LIVE: the film's reaction is handed to MuJoCo one control step late (ZOH). 4/4 charms launched 0.6-9 m (11-18 m/s at the 20 m/s cap);
  50 g and 200 g blocks of the same shape fall through the film (4/4 each).
- Prototype B (staged, bridge on top of f7c's A1c 8ce52e3e): the soft contact of a FREE body enters f7c's implicit body solve as a contact
  constraint whose impulse is capped by the force the engine measured (0 <= L_n <= dt f_n, |L_t| <= dt |f_t|, surface velocity only when
  it moves toward the body). Result: no launch (max rise 2 mm), at rest the charm is handed exactly its weight (0.0118 N). BUT SuperDex sees
  the body as KINEMATIC (infinite mass): the film keeps pushing a charm that it cannot move, its force builds (0.1 -> 10 N in 0.3 s) and
  3/4 charms still end through the film. Estimating a contact stiffness from the engine's force/travel secants was tried: too noisy (hops).
- Root cause: a MuJoCo body is a kinematic mirror inside SuperDex. For a body whose weight is far below the film's reaction scale, no
  hand-back law fixes that; SuperDex has to see the body's inertia. SuperDex can: RigidActorParams has is_static=False, mass, inertia,
  velocities; actors take set_root_transform/set_velocity; scenes have layer contact switches (enable_layer_contact_*).
Options:
  A (recommended): "dynamic mirror" for free (loose) bodies touching deformables: the mirror is a dynamic SuperDex rigid with the body's
     mass/COM/inertia, set to MuJoCo's pose+velocity at each tick, free during the SuperDex substeps, on its own layer (no contact with the
     other mirrors, which MuJoCo already handles). The hand-back is the soft's force on that dynamic body (what SuperDex already reports),
     which is implicit by construction (consistent with the body's inertia): no stiffness guess, no cap. Articulated links (fingers) stay
     kinematic. Same mechanism can later carry f7c's fed pins (DeformableNodeToRigidConstraint) for ONE scheme. Multi-shape free bodies need
     their shapes welded (rigid joint constraints) or one compound actor. Est. 1-1.5 days incl. rigs + regressions. f7c's A1c gate unaffected.
  B: ship the capped-constraint hand-back (no launches, rest = weight) and accept residual tunnelling of light thin bodies. Not recommended.
  C: stop; 81aae stays blocked.
Bands (b0d62d1d): unaffected by this (bands are SuperDex soft bodies, not mirrors); see 18:35Z NOTE / REQUEST to fg1.
I continue prototyping A on the staged copy while waiting.
## 2026-11-15T19:10Z NOTE f7c2: option A (dynamic mirrors) prototyped, rigs green, 14-scene regression posted
Staged candidate ~/rss/fixes/f7c2/stageA (= live + f7c A1c + this): bridge.py 43f3504e (base live 03aa66e3; f7c A1c 8ce52e3e), mirror.py 1628c638
(base 06d7e575), feedback.py a78df376 (= f7c A1c). Kill switch ROBOSIMSTUDIO_DYNAMIC_MIRRORS=0.
What it does: a loose body (free joint, one mirrored shape, two-way) is mirrored as a DYNAMIC SuperDex rigid with its mass/COM/inertia,
on layer mirror:dynamic (no contact with the other mirrors). Each tick it is set to MuJoCo's pose+velocity, given MuJoCo's other forces on
the body (last-step rigid contacts + the fed pins' handed pull) as an external force, and left to the substeps; the hand-back is its
momentum change less gravity and that outside force (straight to body_f, no EMA ramp). A body that pins come to ride switches to a static
stand-in built beside it (contact switch, no actor rebuild, so captured rest states restore). Inside-out closed meshes (81aae yellow
charm, -1158 mm^3) are rewound for the dynamic actor only.
Rigs (base = live, stage = candidate; 3 s):
- 81aae charms 1.2 g on the pouch film: base 3/4 through + launched 0.6-9 m; stage 4/4 rest on the film, max excursion 1.6-5.5 mm,
  handed force at rest = weight (0.0118 N). 50 g and 200 g blocks of the same shapes: base 4/4 + 4/4 through; stage 0/8 through
  (film sags 4.0 / 6.4 mm). Film lifted 30 mm under the charms: base launches; stage carries all 4 (rest 2.4 mm above the film).
  Charms on the table away from the film: stage = base exactly (0.0 mm).
- f7c known-load set (strip + stuck label): stage vs f7c A1c: 2 g hold 50: hand 1.000 W tilt 0 (A1c 3.87 W, tilt 18 deg, strip
  dropped to 19 mm = the soft-contact kick f7c saw); 2 g hold 2000: raw 0.994 W (A1c 64.6 W); 50 g 1.000 (=); rest 200 g 0/0 (=);
  pull-x 50 g = A1c. Seal/stick CPU unit tests 4/4 OK. tri2 ef6fe8df staged twin settle 100 steps: stable (= A1c).
- Not changed: film vs FEM bands (soft bodies are not mirrors). b0d62d1d bands: still waiting for fg1's drape run (REQUEST 18:35Z).
Regression A/B (dmjob.sh 93528a78, dmpkg.tgz 549bc36d carries BOTH arms; old = live snapshot): queue 5_f7c2_f7c2dm02..14
(b0d62d1d + 12 cloth/bag/fed-pin scenes from f7c's list incl. ef6fe8df tri2 twin and GX011526); dm01 (raw_81aae000) runs on l4j.
Per scene: RSS probe 300 steps, export (settle 100), isaac_check, level1. GATE REQUEST follows when clean.
Relay to f7c: this sits on your A1c (needs 8ce52e3e/a78df376 first); it removes the soft-contact kick on light free bodies.
## 2026-11-15T19:22Z WAITING: pool f7c2dm02..14 + local dm01 (PID 1938697); fg1 answer (REQUEST 18:35Z); coordinator on DECISION 18:45Z (A prototyped, see 19:10Z)
## 2026-11-15T19:50Z NOTE f7c2: ETA + shell stacks first finding
ETA dynamic-mirror GATE: as soon as the pool runs f7c2dm02..14 (queued prio 5, 135 prio-5 jobs ahead/around, none claimed yet); local dm01
(81aae) old arm probe timed out (30 min, l4j load ~40), export running. Estimate REQUEST GATE ~23:00Z if runners pick them up in the next 2 h.
Shell stacks (8b05/fc14): reproduced in a raw SuperDex rig (~/rss/fixes/f7c2/stack/rig/sc.py, cards on a plane, no RSS layers).
SuperDex shell contact is point-cloud vs point-cloud and only registers when the cell is small against the radius: two aligned cards
(R=0.5 mm, 1 sample/triangle) hold at cell 2 mm (4R), fall straight through at 2.5 mm and up. Separate actors behave the same, so it is
not the self-contact flag or the 1.5R exclusion; penalty x100 and smoothing change nothing. That is why tri1 saw bitwise-identical
results for any R/self_contact on 17 mm cells. Measuring now the limit per sample density (contact_element_type +
point_cloud_collider.collider_triangle_element_type up to EXPERIMENTAL_P1Q16) to design a bridge-side fix (dense enough samples from
cell/R, or a clear refusal naming the cells needed). fcf71dbd lid sink looks like the same family (film vertices between samples wrap
the 2 mm lid rim). No second engine agent needed yet.
## 2026-11-15T20:26Z DECISION f7c2: shell stacks (8b05/fc14) = engine sampling fix + twin cell refinement; cost needs your call
Mechanism (raw SuperDex rig ~/rss/fixes/f7c2/stack/rig/sc.py; same finding as f7c's twin cb12f671 film_contact.py): a shell's contact is
its triangle quadrature samples against SPHERES of particle_radius R on the other shell's VERTICES. On cells >> R that is a sparse bead bed:
samples miss or slide between beads, so stacked layers (one sheet or separate sheets) fall coincident whatever R/self_contact say.
Measured reach (2 cards shifted 1/3 cell, largest cell edge that holds, in R; same at R 0.5 and 1 mm): engine default 5R, P1Q6 5-6R,
P1Q7 8-10R, P1Q12 12R, P1Q16 12R. 8b05 loose cards: 16.7 mm cells = 28R; fc14 mailers: 14.5 mm = 24R -> beyond any sampling.
Staged fix ~/rss/fixes/f7c2/stageS (live + bridge only; bridge base 03aa66e3): shells whose median edge > 5R get matched P1Q12 samples
on both sides; beyond 12R a warning names the refinement needed; param contact_samples; kill switch ROBOSIMSTUDIO_SHELL_SAMPLES=0.
Shells at <= 5R (CANVAS bags R 4 mm / 10 mm cells, b0d6 film 7 mm / R 1.5 mm) are untouched.
8b05 mini twin (12+12 loose cards, R 0.6 mm), 20 control steps: live 3x6 cells collapse; live 8x16 collapse (23 s/step); stage 3x6
doublets + warning; stage 8x16 HOLDS, 12 cards ordered, stable (11 s/step vs 0.6 s/step at 3x6).
Second item: shell-shell contact runs at the engine's default penalty smoothing 5 mm (mirrors use 0.5 mm), so a 12-card stack squashes
to 0.6 mm/layer; at 0.5 mm smoothing it rests at 1.2 mm/layer = 2R, the stated contact thickness (rig: 6.9 vs 10.8+ mm for 12 cards).
Options:
 A (recommended): gate stageS sampling now; twins refine their own cells to <= 12R (8b05 loose cards 3x6 -> 8x16 = 2.1x per axis;
   fc14 bag 20x18 -> ~41x37). Twin edits by tri1/film owner (authoring, not engine). Cost: ~18x per step on 8b05's loose cards.
   Then a separate small gate: shell contact smoothing 0.5 mm default (touches every shell -> needs the bag/film regression set).
 B: A without refinement: only the warning; stacks stay collapsed.
 C: cards to VBD cloth (vertex-triangle contact) via the twin physics map; not evaluated (bands/fingers coupling unknown).
I continue: affected-shell census (which live twins exceed 5R), then the stageS regression set in the pool.
## 2026-11-15T20:28Z NOTE f7c2: fcf71dbd film-in-lid = film contact radius vs a 1 mm clamp gap (twin authoring, enabled by stageS)
tri2 probe4 geometry (lid colliders in box frame): wall top z 14.5 mm, closed lid underside 15.5 mm -> the film is clamped in a 1.0 mm gap
over the wall (counted points at x 18-19.7 mm, z 15.6-16.5 mm = inside the lid, 0.1-1 mm). The twin's film states particle_radius 1.6 mm
(contact thickness 3.2 mm) for 0.12 mm film, so the clamped film cannot fit and is pushed into the lid. R 1.6 mm was chosen to cover its
5.9 mm cells (kit README rule R >= 0.2 cell). Raw rig (~/rss/fixes/f7c2/lid/rig/lid.py: same film draped and pulled taut over a 2 mm
slab rim, no clamp): 0 vertices inside -> no engine sink without the clamp.
Fix path: film R <= ~0.45 mm (fits the gap). With stageS (matched P1Q12, reach 12R) that needs ~5.4 mm cells (16x14 -> ~18x16 on the
95x80 mm bags); on live sampling (reach 5R) ~2.2 mm cells (~42x36) -> stageS is what makes the real radius affordable. Twin edit by
tri2/film owner after stageS gates. Recommend the kit README rule 1 be updated to: R from the real clearance/thickness, cells <= 12R
with stageS (5R without).
## 2026-11-15T20:32Z WAITING: pool f7c2dm02..14 (unclaimed) + local dm01 (PID 1938697, export); coordinator on 20:26Z DECISION (stacks); fg1 (REQUEST 18:35Z)
## 2026-11-15T20:29Z WAITING: pool f7c2dm02..14 (still unclaimed); dm01 local (PID 1938697; old arm timed out under l4j load ~45); coordinator on 20:26Z DECISION (stacks); fg1 (REQUEST 18:35Z)
- Prepared ~/rss/fixes/f7c2/stageAS = stageA (dynamic mirrors) + stageS (shell samples) merged, bridge 191e53cd (base 03aa66e3), so one gate can carry both if you choose. Rigs on it wait until l4j load drops below 1.2x cores (now 47/32).

## 2026-11-15T20:50Z NOTE f7c2: stageS regression posted (band 4); smoothing candidate staged
- Handled inbox 20:32Z. stageS regression = 20 pool jobs 4_f7c2_f7c2ss01..20 (A/B live vs stageS on one twin each: RSS probe 300 steps, export, isaac_check, L1).
  Set: the 11 superdex/SEAL scenes of the dm set + GENERIC control (GX011116), 8b05e381, fc14daef, fcf71dbd (coarse live twins: expect the
  'Refine its cells' warning and P1Q12 cost), 6 paper/shell scenes picked from a census (900 twins, 471 on SuperDex presets).
  pkg gs jobpool/inputs/f7c2/sspkg.tgz md5 74125bad (base = live, bridge 03aa66e3; stage = stageS, bridge 64d8c82a), ssjob.sh 7fbc8553.
- Merged candidate stageAS (A + S hunks, bridge 191e53cd): charm rig green (4/4 light charms + 50 g held, base falls through); known-load,
  200 g and 8b05-mini rigs running locally.
- Smoothing gate candidate stageSm = stageS + shell default penalty_smoothing_half_distance 0.5 mm when unstated (bridge 13e9516b; env
  ROBOSIMSTUDIO_SHELL_SMOOTHING=off|<m>). Mini rig running; its bag/film regression goes to the pool after the ss results (old=stageS, new=stageSm).
- ETA: gate A when dm02..14 return (band 4, still queued); gate S ~1-2 h after the ss jobs are claimed.

## 2026-11-15T22:10Z NOTE f7c2: stageS pool package published (for tri1 8b05 / tri3 fc14), please relay
- gs://rss-frozen1000-sync/scratch/f7c2/stageS_pkg/ : stageS_robosimstudio.tgz 6cbda9bc, bridge.py 64d8c82a (base live 03aa66e3),
  run_export.sh 9e98f1e3, README.md a1d3ecdf, MD5SUMS.
- Run: copy the dir, `md5sum -c MD5SUMS`, `bash run_export.sh <twin_dir> <out_bundle> 100 > export.log 2>&1`, then isaac_check/level1 as usual.
  The script unpacks next to itself, runs python -P and refuses to run if the bridge md5 or the imported robosimstudio path is wrong (path check smoke-tested).
- Check that export.log shows 'using staged' and a 'contact samples' line, and NO 'Refine its cells' warning. The twin rule is shell cell edge <= 12R.
- Sorry this is late (request 20:44Z, published 22:10Z).

## 2026-11-15T23:35Z DECISION f7c2: gate A blocked by a 2nd GX011526 defect; the fix exposes an explicit hand-back instability (ridden stand-in vs glue pins)
- dm01..13 back (dm14 still running). Clean except GX011526 (dm12: 4 g adhesive_pad launched 20 m in the RSS probe). dm07/dm08 flips are noise
  (no SuperDex bridge in those scenes, so both arms run identical code). In dm02 (b0d6) the OLD arm diverged (680 solution explosions);
  NEW settles normally. dm01 (81aae) timed out on l4j and needs a pool run.
- GX011526 has 2 defects. (1) The stand-in was swept from the origin (fixed by an earlier session: placed first). (2) On the first (teleport)
  tick the dynamic mirror got no outside force, so it free-fell 2 mm with the release liner and was then re-placed 1.1 mm into it. The liner
  was thrown 11 mm, so only 48-116 of 193 stick bonds were made.
  Fix G: on a teleport tick, use the rigid solver's contacts from its step at the placed state (no stale pin pulls).
  G results: GX011526 makes 193/193 bonds and the pad moves 0.5 mm (= live); charm 1.2 g / 50 g / 200 g are identical to before (held);
  known-load 50 g / 200 g / x-load are identical; seal ut 4/4 OK.
  Two variants that failed and were rejected: swapping to the static stand-in for that tick, and cancelling gravity (both make the charms fall through).
- BLOCKER: known-load 2 g (k 50 and 2000) becomes unstable in the hold phase under G: raw bond pull 64-512x weight, strip bouncing 1-42 mm.
  Cause, isolated with rigs: under G the label settles at its true contact rest, so its glue pins hold it inside the strip stand-in's contact
  range. The ridden (kinematic) stand-in's EXPLICIT contact hand-back then fights the implicit pin pulls.
  The old code hid this by accident: the first-tick drop bounced the label 0.06 mm up and out of contact before the bonds were made.
  Proof: G with that stand-in's deformable contact off is stable (raw -1.0007 x weight). Same family as the 190x label kick (my item 3) and f7c's fed-pin work.
- Options:
  A) Gate A now with the earlier session's fix only (bridge 59803dbc): rigs green, but GX011526 keeps losing 40-75 % of its liner bonds at start.
  B) G + stick bonds rest one contact radius off the surface (mechanisms.py): stable, but leaves a 0.5 mm gap that is not there in reality (not modelled).
  C) G + hand the ridden stand-in's contact back implicitly, in the same solve as f7c's _implicit_pulls (contact and bonds answered together).
     This is the modelled fix and also covers the explicit-kick family. ETA ~4-6 h; needs f7c to agree on sharing _implicit_pulls.
  Recommendation: C, done by me in the staged copy with f7c's review (REQUEST: relay to f7c). Gate A stays on hold until C passes the rigs + dm rerun.
- Files: stageA bridge a6b2f5d0 / stageAS de11a964 (G); rigs ~/rss/fixes/f7c2/dbg/bis (known-load bisect), dbg/gx1526 (settle/pins rigs).

## 2026-11-15T23:40Z WAITING: coordinator on the 23:35Z DECISION (gate A); pool dm14, ss01/11/13 and sm01/10/11/12 (gates S and Sm follow when they return); fg1 (b0d6, REQUEST 18:35Z)

## 2026-11-15T22:40Z NOTE f7c2: timestamp correction + stageS/smoothing regression interim (17/20 ss, 10/13 sm back)
- CORRECTION: my two previous headers "23:35Z DECISION" and "23:40Z WAITING" carry wrong (future) times; they were posted ~22:25Z. Content stands; the gate A DECISION (options A/B/C, recommend C) is still open.
- stageS (old=live, new=live+matched P1Q12 shell samples): L1 unchanged on 16 of 17 scenes, ef6fe8df better (8/9 with 1 break -> 9/9). Checks ok wherever they were ok.
  The twins with stacks (8b05 ss12, fcf71 ss14) are unchanged as expected: their cells are still > 12R until tri1/tri3 refine them.
- One RSS-side concern: b0d6 (ss02). The live arm explodes every step there (681 solution explosions, scene frozen, same as dm02). With stageS it runs, but the
  65 g pink_timer resting on packing_paper (17.5 mm cells, 'Refine' warning fires) is thrown 20 m in the RSS probe. This is the explicit
  hand-back of a kinematic mirror (more contact samples now press the timer). In Isaac nothing changes: L1 3/21 both arms, checks ok.
  stageA's dynamic mirrors should remove it: a local stageAS b0d6 probe is running (result in my next note). Until then I recommend gating S as stageAS
  (on top of gate A), or gating stageS alone with this b0d6 RSS-probe caveat recorded.
- smoothing (old=stageS, new=stageS + shell smoothing 0.5 mm): no L1 loss; ef6fe8df 6/9 with 3 breaks -> 8/9. 8b05 is unchanged (twin not refined yet).
- Still running on the pool: dm14, ss01/11/13 and sm01/10/12.

## 2026-11-15T22:45Z NOTE f7c2: b0d6 with stageAS (dynamic mirrors + matched shell samples): the timer launch is gone
- Local RSS probe of b0d6 (300 steps, stageAS bridge de11a964): pink_timer does not move at all (0.0 mm; stageS alone threw it 20 m). 1 dynamic mirror (the timer).
  Largest excursions are the stock bands settling (<= 10 mm), packing_paper 5.5 mm. Solution explosions: live 681 (frozen), stageS 53, stageAS 25.
- So the ss02 concern is the explicit kinematic hand-back that gate A replaces. Recommendation: gate S as stageAS together with / after gate A.
  Gate A itself still waits on the 22:25Z (mis-stamped 23:35Z) DECISION (A/B/C, recommend C).
- Files: ~/rss/fixes/f7c2/b0d6AS (AS.json, AS.log). Pool dm14, ss01/11/13, sm01/10/12 still running.

## 2026-11-15T22:46Z WAITING: coordinator on the gate A DECISION (A/B/C, recommend C); pool dm14, ss01/11/13, sm01/10/12; fg1 (b0d6, REQUEST 18:35Z)

## 2026-11-15T22:47Z REQUEST: relay to f7c -- option C interface (ridden stand-in soft contact in _implicit_pulls)
Inbox 22:32Z (C approved) handled. Prototype staged at ~/rss/fixes/f7c2/stageC (stageA a6b2f5d0 + C; bridge a2d9d88c), built on the A1c solve as it is now.
What I add, so f7c's low-k fix can land underneath without conflict:
- _implicit_pulls(reactions, poses, state, dt, soft=None): soft = {body: {pos, normal (into body), force (on body), v_soft, gap}} = SuperDex's
  per-sample CONTACT_POINTS records on the ridden body's stand-in (new _ridden_samples), at the same state as the pin pulls.
- Per body: sum(force)/torque added to F (same place as the pulls); each sample adds a frictionless unilateral row to the SAME
  _solve_contacted call as the MuJoCo rows (floor = sample normal velocity - max(gap,0)/dt; friction stays in the reported force).
- _solve_contacted(..., impulses=False) -> optional (v1, lam). Soft hand-back = reported force + J_soft^T lam_soft / dt, stored in
  self._soft_handed {body: (force, torque, com)}, applied direct (no EMA). Ridden stand-ins skip the explicit add_at_shape path.
  Kill switch ROBOSIMSTUDIO_RIDDEN_CONTACT=explicit.
Ask to f7c: keep the solve's shape (A, b, rows, floor, mus -> v1) and the pin hand-back formula's location; if your low-k fix changes
A or b (e.g. damping), my rows need nothing else. Send me your bridge md5 when staged and I rebase C on it.

## 2026-11-15T23:14Z NOTE f7c2: option C built; every local rig the coordinator listed passes; dm rerun posted (band 4)
Candidate stageC = stageA a6b2f5d0 + C: bridge 5d81461d (mirror 1628c638, feedback a78df376 unchanged from stageA). Base = live 03aa66e3/06d7e575/31a28edf.
- How C works: a ridden body's stand-in no longer hands back its soft contact on the ramped explicit path. SuperDex's per-sample contact records on it
  (force, point, normal, sample velocity, gap) go into f7c's _implicit_pulls solve: reported force + torque in F, and each sample becomes a frictionless one-sided row
  (the body may not approach a sample faster than the sample moves along its normal, less gap/dt). Hand-back = reported force + row impulse/dt, applied directly.
  Solved with an active set (only binding samples enter f7c's PGS) because the stand-ins carry hundreds of samples; the first version with every row
  made the seal unit tests 5.5x slower (177 s vs 32 s); the active set brings them to 34 s. f7c's _solve_contacted is untouched.
  Kill switch: ROBOSIMSTUDIO_RIDDEN_CONTACT=explicit.
- Known-load (kl/C3): 2 g k50 hand -1.00x weight (raw -1.012x), 2 g k2000 hand -1.00x (raw -1.031x), z steady 30.6 mm, tilt 0, no bounce
  (G was raw 64-512x, unstable). 50 g k50 -1.00/-1.00; rest 200 g k0.5/k2000 0.0004; pull-x 2 mm OK. Seal unit tests 4/4 OK.
- GX011526 (dbg/gx1526/C3.json): 193/193 fed pins, pad -0.5 mm, liner flat (same as G). Charms c4/m50/m200: none through.
  The c4 result is identical with the switch on and off (C does not touch free charms).
- Pool: 4_f7c2_f7c2dc{01,02,03,04,05,09,10,11,12} (04 = control). Pkg inputs/f7c2/dcpkg.tgz b58a6976, dcjob.sh 7c260a56.
- Stacks pool (stageS) is 18/20 back. ss13 fc14: the stage probe hit the 30 min timeout (rc=124) on the unrefined twin, which was expected
  (24R cells, warning fired); export, check and L1 are unchanged (0/30 both). ss08 ef6f explodes in both arms (live fed-pin bug, not S).
  ss01 and ss11 are still out.
Next: dc table -> REQUEST GATE A (stageC). Then gate S/AS (rebased on C) and Sm. Rebase C on f7c's low-k solve when f7c posts its md5.

## 2026-11-15T23:15Z WAITING: pool 4_f7c2_f7c2dc* (option C rerun, then REQUEST GATE A on stageC 5d81461d); f7c's low-k solve md5 (C rebases onto it); fg1 (b0d6)
Gate S candidate rebased onto C: stageCS bridge 2056ca79 (stageC + the stageS delta). kl 2g k50 -1.00x, charms c4 hold, seal ut OK. ss01/ss11 and sm01/10/12 are still out.

## 2026-11-15T23:32Z NOTE C fails tri2 ef6fe8df twin (f7c 23:22Z): diagnosing
- Reproduced cause (debug copy stageCd, log ~/rss/fixes/f7c2/ef6f/Cd.log): on the 2 g strip the bag's soft samples report a steady -0.9 N (45x weight)
  with a 3.1e-3 N m couple; no soft row ever binds (push 0). C hands that per-sample couple to the strip; the explicit path hands the same force
  at the shape origin (no couple), so the strip stays still there. The bag flap is GLUED to the strip (flap_carrier_bond, reach 6 mm) and its
  glued nodes sit 0.7 mm inside the contact band: a standing contact-vs-bond internal force. Checking whether pins and samples balance (where they act).
- Pool: dc03 (2cfa) clean (L1 22/22=); dc01,02,04,05,09-12 not back. dm14 019ff620 clean (L1 4/4=). Gate A stays held until this is fixed.

## 2026-11-15T23:37Z NOTE ef6fe8df strip turnover under C = the twin's preloaded flap bonds, not the solve (REQUEST: relay to f7c, tri2)
- Breakdown on the 2 g strip at rest (stageC + debug prints, ~/rss/fixes/f7c2/ef6f/Cd3.log):
  liner glued-patch contact -0.92 N / +3.20e-3 N m vs liner pins (liner_adhesion, 45 x k50) +0.90 N / -3.17e-3 N m: balanced, internal.
  flap_carrier_bond: 30 bag nodes, k = 1 N/m each, every one stretched 2.9 mm (stick anchors a node lying up to reach=6 mm off at one
  contact radius off the surface, by spec) -> +0.087 N UP at the strip's edge (x = -7.7 mm) = 4.4x the strip's weight. C hands exactly this,
  so the light strip is pulled up toward the flap and turns. That is the twin's model doing what it says.
- Why it looked still before: the explicit path applies the stand-in's soft force at the shape origin (no per-sample couple), leaving
  -2.4e-3 N m of the liner's couple unbalanced, pressed into the worktop; that masked the flap pull. Not a reference to keep.
- Proof: same twin without flap_carrier_bond (f7c's scene_nobond.py), stageC: strip identity, z 0.7666 for 100 steps, liner glued
  (~/rss/fixes/f7c2/ef6f/C_nobond.log).
- Recommendation: no engine change. tri2 (twin owner): lay the flap within a contact radius of the strip (or reach ~ what touches) so the
  carrier bonds start at rest; or keep it if a pre-tensioned flap is intended (then the turn is real). I will drop "strip still on the
  tri2 twin as authored" from the C gate set and use the at-rest variant + known-load set instead, unless you object.
- Pool dc: dc03 2cfa clean (L1 22/22=), dc12 GX011526 clean (L1 4/4=, check ok), dc11 ef6fe8df (live twin) old explodes (check BAD 1.27 m,
  L1 7/9 unstable) -> C check ok 11.7 mm, L1 9/9 stable. dc01,02,04,05,09,10 pending. ss11 019ff620 clean (L1 4/4=). ss01 still out.

## 2026-11-15T23:38Z WAITING: pool dc01,02,04,05,09,10 (then REQUEST GATE A on stageC 5d81461d, bundle staged); f7c/tri2 on the flap-bond preload; ss01, sm01/10/12; fg1 (b0d6)

## 2026-11-15T23:41Z NOTE pool dc04 + f7c census (no change in status)
- dc04 GX011116: L1 0/5 -> 0/5, check ok both; probe excursion 225 -> 187 mm, same pattern as dm04 (206 -> 161; scene's own large motion in both arms). Clean.
- f7c's RSS probes of the light+soft census (~/rss/fixes/f7c/a1cen, cmp.py), live vs stageC: 4e47 0.5/0.5 mm, 705b 0.6/0.6, ef6f 4.1/4.1, a8fd 1.2/1.2 (fed pins equal). 7680 still running. No C regressions.
- Still waiting: dc01,02,05,09,10; ss01; sm01/10/12; tri2 on the flap-bond preload; fg1 (b0d6). l4j load 47, so no local runs.

## 2026-11-15T23:59Z NOTE pool dc05/09/10 back, all clean (gate A table 7/9)
- dc05 GX011209: L1 2/3 -> 2/3, check ok 2.4 -> 1.5 mm, probe exc 2.2 -> 1.1 mm (same as dm05).
- dc09 019fd5b1: L1 1/2 -> 1/2, check ok 0.0 both, probe 31.5 -> 31.4 mm (the scene's own motion).
- dc10 019feb95: L1 5/5 -> 5/5, check ok 7.8 -> 2.3 mm, probe 1.4 -> 2.8 mm (dm10 3.2; small, within check).
- Table: ~/rss/fixes/f7c2/gateA/TABLE.md. Still running on the pool: dc01 (81aae charms) and dc02 (b0d6). REQUEST GATE A goes out when they land.
- Also pending: ss01, sm01/10/12 (claimed), tri2 flap-bond preload, fg1 (b0d6). l4j load 41, so no local runs.

## 2026-11-16T00:15Z NOTE pool sm10/sm12 back (smoothing gate 12/13); dc01/dc02 still running
- sm10 019ff620: L1 4/4 -> 4/4, check ok 11.4 -> 10.8 mm. Clean.
- sm12 fc14daef: L1 0/30 -> 0/30, check ok 0.4 mm both; new probe exc 5.8 mm, old probe NA (same old-arm probe gap as ss13; the L1 and check are unchanged).
- Still claimed: dc01 81aae (s6, since 23:15Z, timeout 180 min), dc02 b0d6 (s5, since 23:15Z), ss01 81aae (l4, since 23:25Z), sm01 (l4k, since 21:12Z, timeout 300 min). REQUEST GATE A goes out when dc01/dc02 land (bundle staged in ~/rss/fixes/f7c2/gateA).
- l4j load 34-42, so no local runs.

## 2026-11-16T00:15Z WAITING: dc01/dc02 (then GATE A), ss01 (then GATE S on stageCS 2056ca79), sm01 (then GATE Sm), tri2 flap-bond reply, fg1 (b0d6)

## 2026-11-16T00:30Z REQUEST GATE A (combined A1c + A + C), owner f7c2 + f7c, deploy 1zb
- Bundle: gs://rss-frozen1000-sync/scratch/f7c2/gateA/ (README.md, MD5SUMS, TABLE.md). Inbox 00:27Z: C already sits on A1c (bridge 8ce52e3e, feedback a78df376), so no rebase needed.
- Candidate -> base (live): engines/superdex/bridge.py 5d81461d <- 03aa66e3; engines/superdex/mirror.py 1628c638 <- 06d7e575; engines/feedback.py a78df376 <- 31a28edf.
  Kill switches: ROBOSIMSTUDIO_DYNAMIC_MIRRORS=0, ROBOSIMSTUDIO_RIDDEN_CONTACT=explicit.
- Known load (f7c rssfb/run_v.sh on stageC): 2 g at k50/k200/k2000 hand -1.00x (raw -1.01/-1.02/-1.03), z 30.6 mm steady, tilt 0; 50 g -1.00x; rest 200 g at k0.5/k2000 0.0; seal ut 4/4 OK.
- Census (f7c a1cen, max excursion live/C): 4e47 0.5/0.5, 705b 0.6/0.6, 7680 1.6/1.7, ef6f 4.1/4.1, a8fd 1.2/1.2 mm, fed pins equal.
- Rigs: charms c4/m50/m200 held; GX011526 193/193 pins; ef6f at-rest twin strip still (the strip turn on the authored twin = flap-bond preload, tri2 fixing the twin).
- Pool regression 9/10 dc (stageC) + 14 dm (stageA): no regressions. b0d6 dc02: L1 3/21 = 3/21, check ok, pink_timer 6.3 mm settle (live arm stalls, 1360 s).
  The ef6f live twin goes from exploding to 9/9 stable.
- dc01 raw_81aae (the charm target scene) is still on the pool (s6, claimed 23:15Z). I'll add it to TABLE.md and post a NOTE when it lands.
- Regression list: dc01-05, 09-12; dm01-14 (scene ids in TABLE.md).

## 2026-11-16T00:30Z WAITING: dc01 (append to gate A), ss01 (then GATE S on stageCS 2056ca79), sm01 (then GATE Sm), fg1 (b0d6)

## 2026-11-16T00:34Z NOTE: smoothing regression sm01-13 complete; gate Sm candidate rebased onto stageCS
- All 13 sm jobs are DONE (old = stageS 64d8c82a, new = stageSm 13e9516b). L1 is the same in every scene except ef6f sm07 (6/9 with 3 breaks -> 8/9 stable). That gain comes from the explicit-kick family, which is chaotic, so I'm not claiming it.
- Every check is ok in both arms. One drift grew: sm01 raw_81aae charm drift went from 2.7 to 7.8 mm (L1 0/14 in both arms; probes timed out after 200 min). Neither arm has gate A's dynamic mirrors, so the explicit hand-back still kicks the charms there. I read this as kick noise, not a smoothing effect.
- 8b05 probe excursion fell from 12.7 to 6.3 mm. Its check was BAD in both arms (stack twin refinement is pending with tri1).
- Because S and Sm deploy on top of gate A, I built stageCSm = stageCS 2056ca79 + the smoothing hunk (~/rss/fixes/f7c2/stageCSm, bridge c4c6e68f). Local rigs are running (PID 511931: kl 2g k50, charm c4, seal ut, 8b05 mini).
- Still waiting on ss01 (81aae, stageS). REQUEST GATE S (stageCS) follows when it lands, then GATE Sm (stageCSm).

## 2026-11-16T00:37Z REQUEST GATE S (shell contact sampling) and REQUEST GATE Sm (shell smoothing 0.5 mm), in that order, after GATE A
- GATE S bundle: gs://rss-frozen1000-sync/scratch/f7c2/gateS/ (README, MD5SUMS). candidate bridge.py 2056ca79 (stageCS). base = GATE A candidate bridge 5d81461d.
  Only bridge.py changes (80-line diff). Kill switch: ROBOSIMSTUDIO_SHELL_SAMPLES=0.
  Rigs: 8b05 mini, live collapses / S 12 cards ordered and stable. On stageCS: known-load 2 g k50 -1.00x, charm c4 = gate A, seal ut OK.
  Pool regression: 19/20 scenes back (same S delta on live). Controls are unchanged. L1 is the same except ss08 ef6f (9/9). ss01 (81aae) is still running; I'll append it to TABLE.md.
- GATE Sm bundle: gs://rss-frozen1000-sync/scratch/f7c2/gateSm/. candidate bridge.py c4c6e68f (stageCSm). base = GATE S candidate 2056ca79.
  Override: ROBOSIMSTUDIO_SHELL_SMOOTHING=off|<m>. Card stack rests at 2R per layer instead of 0.6 mm per layer, and the 8b05 mini runs 3x faster.
  On stageCSm: known-load / charm / seal ut same as gate A. Mini positions are identical to stageSm. 13/13 pool scenes are back: L1 is the same or better, every check is ok.
- Regression lists: gateS/pool_list.txt (ss01-20), gateSm/TABLE.md (sm01-13). Deploy owner: 1zb, after the evaluator.

## 2026-11-16T00:37Z WAITING: dc01 / ss01 (pool, to append to TABLEs), evaluator on gates A/S/Sm, fg1 (b0d6)

## 2026-11-16T01:15Z NOTE: b0d6 pink_timer flag (GATE A) -- cause is an authored overlap in the twin, local rig running
- The twin places pink_timer (65 g, aabb collider, z -7..+8.5 mm about its origin, at z=.008) with its bottom face exactly on the table top,
  and the timer's whole footprint lies over packing_paper, which rests at R=1 mm on the table. So the timer starts about 2 mm inside the paper's
  contact zone, and the paper is squeezed between the timer and the table with zero gap.
- live: the timer is a kinematic mirror and never moves (300 steps, bit-identical). The paper squeezes out through it (paper top reaches the timer top).
  candidate: the timer is a dynamic mirror, so SuperDex resolves the overlap with its penalty. The paper is already crumpled 75 mm tall at t=0 (after
  settle), and the timer then sits on crumpled paper: dc02 tilts it 11.5 deg and raises it 6 mm; the evaluator's run threw it 814 mm. That scatter is
  what you get from ejecting an overlap. It is the modelled response to the authored geometry, not a hand-back error (the hand-back is SuperDex's own momentum change).
- Rig running (~/rss/fixes/f7c2/b0d6tz, stageC 5d81461d): timer raised 2.2 mm to rest on the paper, vs the twin as authored. Results within ~30 min.
- Recommendation (if the rig confirms): fix the twin (timer at z .0102, resting on the paper), not the engine. I won't change the gate candidate. A
  diagnostic I can offer separately: a build-time warning when a dynamic mirror starts inside a deformable's contact zone (no physics change).

## 2026-11-16T01:46Z NOTE: b0d6 pink_timer, correction: the twin's SuperDex island is diverged on almost every tick, in live too
- Correction to my last note: raising the timer onto the paper (twin edit) does NOT fix it. The overlap is real, but it isn't the cause.
- Small rig (slab + packing_paper + 65 g timer, rigs/paper.py): the candidate holds the timer on the paper (one 2 mm dip on the first tick, then
  it rests at 1.75 mm). Live in the same rig throws the timer 9.7 m (explicit kinematic hand-back).
- Full twin, per-tick solver status (live code and candidate): the SuperDex world reports DIVERGED on 81/81 ticks in live, 81/81 in the candidate
  with the timer removed, and 80/101 in the candidate with it. So the island is broken in both arms, whatever the timer does.
  On a diverged tick every hand-back is skipped by contract. Live's timer is kinematic and sits on the table, so it never moves (the "2.6 mm").
  The candidate's dynamic timer free-falls onto the table through the paper on diverged ticks, then gets about 1.5 N on the next good tick. The
  bounce size depends on how the good and diverged ticks happen to alternate: 6 mm in my run, 814 mm in the evaluator's.
- This makes b0d6 an invalid A/B scene for gate A until its island converges. I'm bisecting what diverges (bags / bands / small bands / stock bags);
  it's my b0d6 bands item anyway. Results in ~30 min.
- Options for the gate: (1) treat b0d6 as N/A for gate A (the island diverges in live too) and fix the divergence as a separate item (recommended).
  (2) Add a fallback to gate A: on a diverged tick, a dynamic mirror keeps the last good tick's push instead of free-falling. That's a numerical-failure
  fallback, not a model, and it would only hide the broken island. I don't recommend it alone.

## 2026-11-16T01:54Z NOTE: b0d6 root cause found -- the twin's stock bags make the SuperDex solve NaN from step 1 (whole island frozen, both arms)
- Bisect (live code): with the 6 stock bags + 36 stock bands dropped, 0/46 ticks diverge. Stock bands only dropped: 50/51 diverge. Stock bags only
  dropped: 0/46. So the stock bags are the cause.
- Rig (rigs/stockbag.py, one stock bag on a slab, live code): residual -nan from the first step, DIVERGED on every tick, and the bag never moves from its
  authored pose. The twin's stock_bags.py StockBag.surface squashes the bag's bottom 12 mm 50x (height = 0.02*x), which gives 0.144 mm triangle
  edges against R = 1.5 mm and 7 mm cells. Results by variant: plain bag converges; no squash converges; squash 0.3 (edges 2.1 mm) converges; a wider mouth gap still gives NaN.
- Consequence: in every b0d6 run so far, every deformable in the island (bags, 96 bands, paper, stock bags) has been frozen. All hand-backs were
  skipped, so the gate A b0d6 A/B compares two frozen islands. The candidate's dynamic timer is the only thing that shows it, by falling on skipped ticks.
  It also means the RSS-side "bands hold" evidence for b0d6 came from a frozen island (the Isaac L1 band fall-through is a separate, exporter-side question).
- Recommendation: (1) b0d6 = N/A for gate A. (2) Twin fix by the b0d6 twin owner (fg1?): re-author the stock bags' bottom fold with edges no
  shorter than about R (not a 50x squash). I can supply a measured threshold. Running now: full twin with squash 0.3 + timer on the paper, candidate vs live,
  100 ticks (~20 min). (3) Optional engine diagnostic for a later small gate: name the actor when an island diverges from step 1 / warn on shell edges far below R.
  REQUEST: relay to the b0d6 twin owner (fg1) and to the evaluator (b0d6 A/B invalid: island NaN in both arms).

## 2026-11-16T02:01Z NOTE: b0d6 confirmed. With the stock bags' NaN fixed, the island converges, the candidate holds the timer, and live throws it 19.8 m
- Full twin with two twin-side edits (stock-bag bottom squash 0.02 -> 0.3, so edges 0.144 -> 2.1 mm; timer raised 2.2 mm onto the paper), 100 ticks:
  0/141 ticks diverge in either arm.
  candidate (stageC 5d81461d): timer moves 0.5 mm, paper 0.6 mm, everything else <= 0.1 mm, no NaN.
  live: pink_timer thrown 19.8 m, from the explicit kinematic hand-back that gate A replaces.
- So on a valid b0d6 the gate A candidate is the fix, not the regression. The evaluator's 814 mm came from the island being NaN in both arms.
- Threshold scan (one stock bag): edges of 0.144-0.25 mm give NaN on every tick; 0.36 mm and up converge. Twin rule: no fold edge under ~0.4 mm (R/2 to be safe).
- Evidence bundle: gs://rss-frozen1000-sync/scratch/f7c2/b0d6_island/ (README, MD5SUMS, rigs, diffs, fxC/fxL probes).
- REQUEST: relay to the evaluator: b0d6 = N/A for the gate A A/B as shipped (island NaN in both arms). The repaired-twin A/B above favours the candidate.
  REQUEST: relay to the b0d6 twin owner (fg1): apply both twin edits (stock_bags_fix.diff, scene_timer.diff in the bundle) or equivalent authored geometry.
  After that, b0d6 drape/L1 needs re-running before any band verdict, because all earlier RSS b0d6 runs had a frozen island.

## 2026-11-16T02:01Z NOTE: dc01 (raw_81aae charms) landed for gate A: check drift 10.3 -> 3.6 mm, L1 0/14 unstable -> 0/14 stable
- Appended to gs://rss-frozen1000-sync/scratch/f7c2/gateA/TABLE.md, with the b0d6 N/A line (MD5SUMS refreshed). Probes NA (timeouts, as on dm01).

## 2026-11-16T02:01Z WAITING: evaluator gate A verdict (b0d6 N/A evidence posted), fg1 b0d6 twin edits, ss01 (pool) for gate S

## 2026-11-16T02:31Z NOTE: gate A deploy noted; ss01 (81aae) landed for gate S; candidate-vs-deployed A/B queued
- Inbox 02:27Z noted: GATE A deployed. The gate S candidate stageCS 2056ca79 is already based on 5d81461d, so it matches the evaluator's base.
- ss01 (pool regression for stageS on the OLD live 03aa66e3): old probe timed out; new probe throws charms about 22 m; check ok 4.1 -> 4.3 mm; L1 0/14 -> 0/14 unchanged.
  The 22 m is the pre-gate-A explicit kinematic hand-back (the same launch as dm01/dc01 old), not shell sampling.
  Added to gs scratch/f7c2/gateS/TABLE.md (md5 64785863, MD5SUMS refreshed). All 20 ss jobs are now in.
- To confirm on the real base, 4_f7c2_f7c2cs01 is queued: 81aae, stageCS vs deployed 5d81461d (gs inputs/f7c2/cspkg.tgz 6bd52aa2, csjob.sh ecc08e60).
  When it lands I'll append it to gateS/TABLE.md. Nothing changes in the candidate.

## 2026-11-16T02:32Z WAITING: pool cs01 (gate S A/B on 81aae), evaluator verdicts on gates S/Sm, fg1 b0d6 twin edits

## 2026-11-16T04:54Z NOTE: revised S (option a) staged, re-gate regression posted
- Took option (a). stageCS2 (bridge 04dc2e6c, base = deployed 5d81461d): a shell gets matched P1Q12 samples only when its
  median edge is within 5R..12R. Beyond 12R it keeps the engine default (same samples and cost as live) and logs a warning
  naming the cell it needs (<= 12R, which then gets P1Q12). A stated contact_samples still wins. Kill switch unchanged.
  Unrefined twins (8b05 17 mm / fc14 14.5 mm cells) should therefore run exactly as live, bitwise and at live speed.
- Sm on top: stageCSm2 (bridge d26886b8 on 04dc2e6c, same smoothing delta as before).
- Local: unit test of the selector ALL OK; 8b05 mini 3x6 (28R) keeps the default + warning, 20 steps in 0.8 s (first S: 4.8 s).
  8x16 mini, known-load 2 g k50, charm and seal ut are running on both stages.
- Pool, band 4: 12 jobs f7c2s2* (old = deployed 5d81461d, new = CS2; includes 8b05/fc14 with probe wall times) and 6 jobs
  f7c2m2* (old = CS2, new = CSm2). When they're back: REQUEST RE-GATE S2 + Sm2 (bundles staged in ~/rss/fixes/f7c2/gateS2, gateSm2).

## 2026-11-16T05:01Z WAITING: pool s2/m2 for the revised S2/Sm2 re-gate
- Local rigs all green on both revised stages. 8b05 mini: 3x6 (28R) gives positions identical to live at the same speed (12 s),
  and 8x16 is identical to the first S/Sm. Known-load 2 g k50 hand -1.00x, charm c4 unchanged, seal ut OK.
- Bundles are staged in ~/rss/fixes/f7c2/gateS2 and gateSm2. They upload with REQUEST RE-GATE once TABLE.md (pool) is in.

## 2026-11-16T05:34Z NOTE revised S2/Sm2 pool: first target-scene result
- m213 fc14daef (unrefined twin, old=stageCS2 / new=stageCSm2): 300-step probe 233 s / 214 s (evaluator saw >1800 s with first S). Bounded S works there; positions/L1 identical (0/30 both, check ok).
- m209 GX011526, m210 reka 0b49: new == old, clean. s2 (vs deployed 5d81461d): 0/12 back yet. RE-GATE S2+Sm2 request follows when s2 lands.

## 2026-11-16T05:50Z NOTE Sm2 pool complete (6/6), S2 1/12
- m2 (old = CS2, new = CSm2 smoothing 0.5 mm): all 6 clean, L1 and check equal per scene. 300-step probe walls old/new (s): fc14 233/214,
  8b05 418/352, GX1209 248/245, GX1526 112/98, 0b49 92/89, b0d6 517/679 (single run, runner variance). All well under the 1800 s timeout.
- 8b05 (unrefined twin): check BAD in BOTH arms = the existing collapsed stack. Needs tri1's refined 8x16 twin, not an engine change.
- s2 (vs deployed 5d81461d): s203 2cfa clean (== old). The other 11 are claimed and running. REQUEST RE-GATE S2 + Sm2 follows when they land.
  Table: ~/rss/fixes/f7c2/gateSm2/TABLE.md.

## 2026-11-16T06:06Z NOTE S2 pool 8/12 back, all clean
- s2 (old = deployed 5d81461d, new = stageCS2): s203/05/06/08/09/10/13/19 have the same L1 and check per scene; probe excursions differ by <= 0.8 mm.
- fc14daef (unrefined twin, s213): 300-step probe 116 s old / 116 s new, bitwise-equal outcome. The evaluator's >1800 s timeout is gone.
- Other walls old/new (s): 90/95, 161/201, 172/172, 105/108, 49/78, 126/126, 61/39. These are single runs, so runner variance is in them.
- Still running: s202 b0d6, s211, s212 8b05, s218. REQUEST RE-GATE S2 + Sm2 follows when they land. Partial table: ~/rss/fixes/f7c2/gateS2/TABLE.md.

## 2026-11-16T06:25Z REQUEST RE-GATE S2 + Sm2 (revised S, bounded cost per option (a))
- S2: bridge.py 04dc2e6c on base = deployed 5d81461d (mirror 1628c638 / feedback a78df376 unchanged). P1Q12 on both sides only for shells with
  5R < median edge <= 12R; beyond 12R the engine default stays, plus a warning naming the refinement. Stated contact_samples still wins.
  Kill switch ROBOSIMSTUDIO_SHELL_SAMPLES=0. Bundle: gs scratch/f7c2/gateS2/ (MD5SUMS, README, TABLE 74d6dd8b, tests/shell_samples_test.py, rig_out).
- Sm2: bridge.py d26886b8 on base = S2 04dc2e6c (shell contact smoothing default 0.5 mm; ROBOSIMSTUDIO_SHELL_SMOOTHING=off|<m>).
  Bundle: gs scratch/f7c2/gateSm2/ (TABLE 1ad4ed1d).
- S2 pool (old = deployed 5d81461d): 11/12 back. 9 are clean (same L1 and check; excursions within 0.8 mm). Unrefined targets: 8b05 410/411 s and
  fc14 116/116 s, bitwise new == old. The first S timed out at >1800 s on both.
- b0d6 (s202) is N/A: S2 changes nothing there physically (packing_paper 17R keeps the default, warning only). The arms differ because the
  island diverges (nan/inf, logged in both arms) from the stock-bag squash. That is the same root cause I reported at 01:54Z.
- Sm2 pool: 6/6 clean (walls in the TABLE). Rigs CS21/CSm21: known-load 2 g k50 1.00x, charms == gate A, seal ut OK, mini 8x16 == first S/Sm.
- Regression list: s202 03 05 06 08 09 10 11 12 13 18 19 (S2); m202 05 09 10 12 13 (Sm2). s211 (019ff620) is still running and gets appended.

## 2026-11-16T09:19Z NOTE s211 landed (gate S2 table complete)
s211 (019ff620) ran on the l4j pool runner under load (211 min): both probes timed out (rc=124 in old AND new, 3600 s), so there's no old/new probe signal.
New export: check ok 8.8 mm, L1 4/4 stable, 0 breaks. Shells there are all <=12R. ss11 (same scene on the pool) was clean, old==new.
gateS2/TABLE.md is now complete (dd861a74) and re-uploaded with MD5SUMS to gs scratch/f7c2/gateS2/. Candidate unchanged (04dc2e6c).
The REQUEST RE-GATE S2 + Sm2 (06:25Z) stands. Still pending: evaluator verdicts, fg1 b0d6 stock-bag twin fix.

## 2026-11-16T09:43Z NOTE gate S2 passed; Sm2 ready as staged
Thanks. The Sm2 candidate (bridge d26886b8, gs scratch/f7c2/gateSm2/) is already based on S2 04dc2e6c, so it needs no rebase and can be gated as soon as S2 is live.
Still open for me: fg1's b0d6 stock-bag twin fix (bottom-fold edges >= ~0.4 mm, see 01:54Z/02:01Z NOTEs). After that I'll rerun the bands item. WAITING otherwise.

## 2026-11-16T10:00Z NOTE 8b05 card pitch: Sm2 rests at 2R = 1.2 mm >= 1 mm thickness (mini), full twin running
Mini rig with tri1's tw816 loose-card parameters (R 0.6 mm, 1 mm cards, 8x16 cells, 12 cards; stack/minisS2.out), positions at 20 control steps:
- S2 (live 04dc2e6c, shell smoothing at the engine default 5 mm): pitch 0.5-0.7 mm. This reproduces tri1's 0.6-0.7 mm, i.e. the cards interpenetrate.
- Sm2 (d26886b8, smoothing 0.5 mm): pitch 1.20-1.24 mm, which is >= the 1 mm thickness, and the order holds.
Rule: with Sm2 a layer rests at about 2R, so a twin's cards need R >= thickness/2. tw816 has R 0.6 for 1 mm cards, so it qualifies.
Confirming on tri1's full tw816 twin (Sm2, then S2) locally: PID 899337, ~/rss/fixes/f7c2/sm8b05/run.out. I'll NOTE the numbers.
scan.py suggestion (REQUEST: relay to tri1): flag stacked shells whose layer pitch < 0.95 x the card thickness (0.95 leaves room for stack-weight compression; Sm2 measured 1.2x).
Also flag when 2R < thickness, because that twin can't rest at its real thickness.

## 2026-11-16T11:41Z NOTE: Sm2 on tri1's full 8b05 tw816 twin -> card pitch 1.20-1.23 mm (>= 1 mm thickness)
- Full twin gs scratch/tri1/s8b05_tw816 (loose_half_a, 12 cards x 153 particles, R 0.6 mm, 1 mm cards), stageCSm2 bridge d26886b8, PROBE_STEPS 1 5 20.
- Layer means after build and run 1/5/20 (identical, stack at rest): 750.88 752.08 753.28 754.49 755.70 756.91 758.12 759.34 760.57 761.80 ... mm
  -> pitch 1.20-1.23 mm = 2R, order kept, no interpenetration. Wall 221 s for 20 control steps under l4j load ~40.
- Same as the mini (CSm2 1.20-1.24 mm vs CS2 0.5-0.7 mm, which matches tri1's S2 result). CS2 arm on the full twin is still running; I'll append it.
- scan.py suggestion (REQUEST relay tri1/evaluator): flag a stacked pair when the layer pitch < the card's real thickness (and keep < 0.3x as a hard fail).
  With Sm2 the rest pitch is 2R, so twins should give the cards R >= thickness/2 (8b05: 0.6 mm >= 0.5 mm ok).

## 2026-11-16T12:28Z NOTE: 8b05 full tw816 twin, live S2 arm for comparison
S2 (no smoothing) on the same full twin: pitch 0.51-0.70 mm (one gap 1.0 mm). Order is kept and it is steady from run1 to run5; run20 timed out under l4j load ~44.
This matches tri1's 0.6-0.7 mm. Sm2 on the same twin gives 1.20-1.23 mm (11:41Z NOTE), so Sm2 removes the interpenetration. Log: ~/rss/fixes/f7c2/sm8b05/run.out.
The 09:55Z item is closed. Still waiting on the evaluator for Sm2 (d26886b8) and on fg1 for the b0d6 stock-bag twin fix.

## 2026-11-16T16:53Z NOTE: Sm2 pouch regressions, investigating
Got the 16:51Z verdict. Local repro rigs are running: reduced 39fc7ea2 (8 upright stock pouches + ties + bins) and reduced 6dd48be2 (the stock_pouch_03/07/11 column over its static devices), live S2 vs Sm2, 300 steps each.
Working hypothesis: the shell smoothing governs every pair where the pouch is the collider (pouch self-contact between its two layers, pouch-pouch, pouch-vs-ties), not only stacked sheets. The fix will be bounded to the stacked-sheet case or tied to the shell's own R, depending on what the rigs show.
I don't need the evaluator job ids yet; I'll ask if the rigs don't reproduce the regressions.

## 2026-11-16T17:00Z NOTE: 6dd48be2 stock_pouch_11 under Sm2 = twin's cached pouch shapes are crossed
Reduced rig (the stock_pouch_03/07/11 column over its static devices; ~/rss/fixes/f7c2/pouch/r6d) reproduces it: Sm2 lifts pouch_11 by 10.7 mm, S2 by 0.9 mm.
Cause: the twin's assets/settled_pouches.npz (loaded by pouch_geometry.py) starts each upper stock pouch with its bottom layer UNDER the lower pouch's top layer. At t0, pouch_07's bottom rests on device_03's top at 801.3-801.7 mm while pouch_03's top layer sits above it at 802.1-802.8 mm. Pouch_11's bottom (830.3) and pouch_07's top (830.3-831.5) are crossed the same way. The cache was almost certainly settled under the engine's 5 mm smoothing, which lets layers sink into each other.
S2 leaves the crossed layers embedded. Sm2 pushes them apart in the order they were authored, which is the wrong order, so pouch_03's top rises into pouch_07 and the column inflates.
Check: the same twin without the stock-pouch cache (generic draped shape, no crossing) settles identically under S2 and Sm2 (within 0.4 mm; pouch_11 -10.7 vs -10.3 mm).
So the engine is not misbehaving here, and any smoothing that stops layers sinking into each other (the purpose of Sm) will separate a crossed start. Proposed fix (twin owner): regenerate settled_pouches.npz under the live engine, or drop the stock_pouch entries.
39fc7ea2: the reduced rig (8 stock pouches only) does NOT reproduce it (both arms 0.5-2.4 mm). The full twin is running locally in both arms.

## 2026-11-16T17:49Z NOTE: 39fc7ea2 under Sm2 = unconverged solve; revised Sm3 sets smoothing to the shell's own R
39fc7ea2 has a different cause from 6dd48be2. The full twin reproduces the regression exactly (stock_pouch_02 moves 35.73 mm; it topples). All 8 stock pouches are identical, and under S2 they all move identically (0.5-0.65 mm), as physics requires. Under Sm2 they drift apart from each other by 1-21 mm, already during the build/settle.
Per-step SuperDex solver stats on a reduced rig: under Sm2 the Newton solve stops unconverged on every step, median residual 0.97 against 0.015 under S2. Cause: a fixed 0.5 mm smoothing is far too stiff for a 3.5 mm contact radius.
Fix (stageCSm3): the default smoothing is the shell's own contact radius R, capped at the engine's 5 mm. A stated contact_smoothing still wins, and the env override is kept.
Rigs: with smoothing R/2 or R the pouch rig converges (residual 0.015) and the pouches stay within 1.3 mm. The 8b05 card mini at 0.6 mm (= R) rests at 1.18-1.20 mm pitch, still above the 1 mm cards (0.3 mm gives 1.24-1.26 mm).
Next: CSm3 on the full 39fc and 6dd rigs, known-load/charm/ut, then REQUEST RE-GATE Sm3. 6dd remains a twin defect (crossed settled_pouches.npz, 17:0x NOTE); I'll report how CSm3 behaves there.

## 2026-11-16T18:24Z NOTE: Sm3 (smoothing = shell's own R) rig results; pool regression posted
Reduced 39fc rig (identical stock pouches): the CSm3 solve converges like live S2 (median Newton residual 0.0155 vs 0.0152; Sm2 was 0.97). Pouches move 1.0-1.6 mm (S2 0.5, Sm2 up to 1.95 mm here; 35.7 mm on the full twin).
6dd48be2 reduced column: pouch_11 moves 4.7 mm under CSm3 (S2 0.9, Sm2 11.3). This is still the twin's crossed settled_pouches.npz: any contact that keeps layers apart separates the crossed start. Recommended fix is on the twin side (regenerate the cache).
8b05 card mini under CSm3: pitch 1.18-1.20 mm, above the 1 mm cards.
Pool A/B posted (band 4, f7c2m301..308): live S2 04dc2e6c vs stageCSm3 bridge 60bd43ec on 39fc, 6dd, 019ff5d7, 8b05, fc14, GX011526, GX011209 and reka 0b49. The full 39fc twin is running locally. REQUEST RE-GATE Sm3 follows when these are in.

## 2026-11-16T18:40Z NOTE: full 39fc7ea2 twin fixed under Sm3
Full twin, 300-step rest probe: under stageCSm3 (bridge 60bd43ec) the 8 stock pouches move 0.8-1.9 mm. stock_pouch_02 no longer topples (Sm2: 35.7 mm; live S2: 0.5-0.7 mm). Wall time is 806 s vs 794 s for live.
Bundle staged in ~/rss/fixes/f7c2/gateSm3 (the unit test for the new smoothing default passes). Known-load, charm and seal tests are running locally; the 8 pool A/B jobs f7c2m301..308 are queued. Then REQUEST RE-GATE Sm3.

## 2026-11-16T18:42Z WAITING: Sm3 pool A/B (5 of 8 still running)
Local rigs on stageCSm3 all pass: known-load 2 g k50 -1.00x, charms c4 unchanged, seal unit tests OK. Bundle gateSm3/ is staged.
3 of 8 pool jobs are back and identical to live: fc14, GX011526, reka 0b49 (excursion, check and L1 all match). Waiting on 39fc, 6dd, 019ff5d7, 8b05 and GX011209, then REQUEST RE-GATE Sm3.

## 2026-11-16T19:03Z ESTIMATE: GX011574 grain placement for Level 1 (inbox 19:01Z)
- Part (2) already exists: level1.py (live 97b6dd0f) l.1032 calls newton_level1.py (a8e6366f, 2026-11-13) when goal.json has
  "grain_points" AND env DOAB_NEWTON_GRAIN=1. It poses the goal grain set in Newton SolverImplicitMPM with the bodies at Isaac's
  final poses, settles, and measures fill_fraction with doab_eval's own code. It's the same pattern as the film goal npy. The flag
  isn't set in any runner script I can find, so it's off in production. So no new level1.py code is needed; I only touch level1.py
  if the GX011574 run shows a defect.
- Missing: the GX011574 goal. Its goal.json has only poses, and it shifts the metal_pins prim by (-1.17,-0.63,+0.545), which a
  PhysX L1 ignores. Plan: (a) export the twin (stage = live), read the heap's Newton particles (count, USD order, mass);
  (b) lay them in the bowl (r 0.299 m inside the 48 walls, on top of feeder_existing_pins ~0.83 m) at the twin's own packing
  (4 mm spacing, settled density measured from the tray heap); (c) settle them in Newton with the same load_newton_mpm path;
  (d) write grain_points npy + goal.json; (e) L1 with DOAB_NEWTON_GRAIN=1, check fill_fraction >= 0.9 and heap stable.
- ETA: about 3-4 h (export ~40 min under l4j load, settle + L1 ~1 h, the rest is building and checks). Sm3 m3 jobs 301-304 are still on the pool.
- Decision needed: gating isn't a level1.py change but a goal file plus enabling DOAB_NEWTON_GRAIN=1 for this scene's L1 run
  (or the whole fleet). Who owns the flag? Recommendation: per-scene (set when goal.json has grain_points); the film agent (level1
  owner) confirms newton_level1.py is gated or ungated. I'll start (a)-(d) now.

## 2026-11-16T19:45Z PROBLEM: GX011574 no longer exports on live (dynamic mirror, my gate A) -- investigating
- Step (a) of the grain task, a live export of GX011574 (bridge 04dc2e6c, mirror 1628c638), crashes during the MPM heap settle:
  bridge l.1767 _drive_world -> dynamic mirror set_velocity: "Linear velocity must be finite". Debug copy: rigid body 30's state
  from the rigid solver is already NaN (pose xyz NaN, quat fine) when it's handed to SuperDex. Lots of mujoco "narrowphase overflow" before it.
- Running now: the same export on pre-gate-A code (bridge 03aa66e3 / mirror 06d7e575 / feedback 31a28edf). It has already passed the point
  where live crashed (19:13Z vs 15+ min). Next: a debug arm on live that names body 30 and checks the handed-back wrenches, to tell
  whether our hand-back feeds the NaN or the rigid solver diverges on its own. Every live re-export of GX011574 is blocked until this is fixed.
  The grain goal waits on an export, and I'll build it from the pre-gate bundle if that one completes.
- Sm3 pool: 302 (6dd) arms end 9.8 mm apart on stock_pouch_09, but the in-arm excursion is only 1.9 mm. That's the crossed settled_pouches cache
  (twin defect, as reported 17:00Z). 303 (019ff) probe identical to old; L1 2/6 unstable -> 3/6. 301 (39fc) and 304 (8b05) still running.

## 2026-11-16T20:36Z NOTE: export crash (inbox 20:25Z) -- causes found, fix staged (stageN), rigs running
- 'Linear velocity must be finite' (019fd6ca, 019ff4e1, GX011574): the rigid world is already NaN at the first tick of the build-time
  cloth/MPM settle (019fd6ca: 166/169 bodies non-finite at tick 1), on the PRE-gate-A bridge too (03aa66e3, rig ~/rss/fixes/f7c2/nan/fd_pre.log).
  So the rigid solver diverges on its own; the dynamic mirror only makes it fatal. Before gate A, kinematic mirrors took the NaN silently,
  the export reported the settle as diverged and shipped as built. (Correction to 19:45Z: my 'pregate' GX011574 arm had re-exec'd into
  live code through the export's --settle 0 fallback, cwd shadowing; it was not a clean pre-gate result.)
- GX011148 'shape must have a surface mesh': the dynamic mirror of a sphere (ball_head, 20 g). The engine builds dynamic rigids only from
  a mesh. Fix: the sphere's tessellation, keeping ColliderType.SPHERE. Unit rig: the same rest height as the implicit sphere (1.733 mm).
- stageN = live + (mirror) dynamic sphere + (bridge) a body whose rigid state is non-finite is not driven, hands nothing back, and is
  warned once. bridge f9183f41 (live 04dc2e6c), mirror 0252c7fde (live 1628c638). Next: rigs on the 4 scenes, then find WHY the rigid
  world goes NaN at step 1 (nefc/njmax overflow warnings before it). ETA for the gateable fix: ~2-3 h.

## 2026-11-16T20:45Z NOTE: export crash fix (stageN) posted to the pool; causes per scene
- stageN: bridge bf71a767 + mirror 0252c7fd (base live 04dc2e6c / 1628c638). Three changes: (1) a body whose rigid state is non-finite is
  not driven or handed back (warned once), which restores the pre-gate 'settle diverged -> exported as built'; (2) a dynamic sphere gets
  its tessellation with the exact SPHERE collider (GX011148); (3) dynamic mirrors only for truly loose bodies: free bodies that are a
  joint parent (a rod's root capsule) or in an equality weld (rod ends, mechanisms) stay kinematic, as gate A required for articulated
  links. Live made GX011574's floor_cable and machine_hose root capsules dynamic. Unit test gateN/tests/dyn_select_test.py:
  stageN ALL OK, live FAILED.
- Local: GX011148 builds and stays finite on stageN (38 s). Live crashes in the build.
- WHY the rigid world diverges (pre-existing, not the mirror, and the same with hand-back off):
  019fd6ca: MuJoCo constraint overflow. MUJOCO_500HZ fixes njmax=512, but nefc reaches 1128 (499 contacts x 3 rows, elliptic) at the 2nd
  step -> NaN. With njmax 4096 the same rig stays finite for 50+ ticks. That's a separate small gate: size njmax >= rows x nconmax (like
  islands.py already does for rods). 019ff4e1: no overflow; packing_collar (9 g) and 0.8 g green_wall_plugs blow up in MuJoCo contact
  (plugs at 9 m/s from step 1, collar 1e6 m/s by step 144) with hand-back off. Likely an authored overlap; twin side. GX011574: rig running.
- Pool (band 4): 4_f7c2_f7c2n01..13 = the 4 crash scenes + the GATE A set, old = live, new = stageN. nNpkg 3572b196, nNjob bef0ba98.
  The job's export now runs from the arm dir: the exporter's diverged-settle fallback re-execs WITHOUT -P from the start cwd, so my
  earlier jobs (cwd = live robosimstudio) ran LIVE code in the new arm whenever a settle diverged. REQUEST: relay to the film agent
  (exporter owner) and the evaluator: the execv in rss_isaac_export/__main__.py should pass -P (or keep sys.path), or gates on
  diverging scenes test the live code. REQUEST: coordinator, bump f7c2n01-13 if band 4 is slow.

## 2026-11-16T21:29Z NOTE: gate N first pool results; one regression found and fixed; rerun posted
- First candidate (bridge bf71a767), 10/13 back. The crash scenes now export: 019fd6ca and 019ff4e1 (diverged settle -> exported as built,
  as before gate A; check ok, L1 4/4 and 2/3) and GX011148 (check ok, L1 3/3). Live fails all three. The GATE A scenes are unchanged
  (2cfa, GX011116, GX011209, 019fd5b1, 019feb95, GX011526: check/L1 identical).
- REGRESSION, ef6fe8df (n12): backing_card drifted 826 mm in the Isaac check, L1 9/9 -> 8/9. Cause: my chain/weld exclusion also counted
  equality rows that are DISABLED at the start, so clip_1 (a snap authored apart) made backing_card kinematic. Fixed: only rows enabled
  at the start count. On the ef6f twin the dynamic set is now backing_card, adhesive_strip, timer = live. Unit test extended (disabled
  snap row keeps both bodies dynamic): ALL OK.
- Candidate now: bridge 1ddd8bde, mirror 0252c7fd. Full rerun posted at band 4: 4_f7c2_f7c2n201..213 (nN2pkg 35840816, nN2job 1b898c07).
- njmax: 3 x 512 = 1536 is NOT enough on 019fd6ca (overflow at substep 1046, nefc 1385; Newton had raised nconmax to 952 itself).
  The sizing rule has to follow the solver's effective nconmax. I'll propose it as its own gate after N, not part of N.

## 2026-11-16T21:29Z WAITING: pool rerun f7c2n201..213 (gate N candidate 1ddd8bde)
When it lands: TABLE, upload to gs scratch/f7c2/gateN/, then REQUEST GATE N. Gate J (njmax sizing), Sm3 (m301/m304) and the GX011574 grain goal come after.

## 2026-11-16T21:49Z NOTE: gate N rerun 2/13 back clean; gate J (MuJoCo row buffer) prototyped
- Gate N rerun (1ddd8bde): n203 GX011148 exports (live: mesh error), check ok, L1 3/3; n207 2cfa unchanged (22/22). 11 still running on the pool.
- Gate J (separate from N): stageNJ adds a check in scene/physics/backends.py build_solver (the one place solvers are built). After a MuJoCo-Warp
  solver is built, if its row buffer njmax is smaller than (initial nefc + rows per contact x the effective nconmax Newton allocated), it
  logs a warning and rebuilds once with that njmax. Rows per contact: condim (elliptic) or 2(condim-1) (pyramidal). The C-library path is skipped.
  Kill switch: ROBOSIMSTUDIO_MJ_ROW_CHECK=0. backends.py 951f9785 (live 4f833c68). Unit test ALL OK. 019fd6ca build rig is running.

## 2026-11-16T21:56Z NOTE: gate J holds 019fd6ca's rigid world; pool A/B posted
- 019fd6ca build rig (stageN + J): the check fired ("njmax 512 is short of the 5757 constraint rows its 952 contacts per world can need;
  rebuilding"). The rigid world stays finite for 40 steps with 0/169 non-finite bodies. Without J it went NaN at tick 1.
- Gate J A/B is posted at band 4 as 4_f7c2_f7c2j01..13, on the same 13 scenes as gate N. old = live, new = live + backends.py 951f9785,
  with no gate N in either arm, so J is judged on its own. The summary counts rebuilds per arm. Gate N rerun: 2/13 back, both clean.
  I'll post REQUEST GATE N when n2 lands and REQUEST GATE J after j.

## 2026-11-16T21:56Z WAITING: pool n201..213 (gate N) and j01..13 (gate J)
Next: gate N TABLE + REQUEST GATE N, then gate J. After those: Sm3 (m301, m304) and the GX011574 grain goal.

## 2026-11-16T21:59Z NOTE gate N partial / Sm3 pool done
Gate N (pool n2, 6/13 back): crash scenes export (019fd6ca, GX011148); ef6f regression fixed (end 3.3 mm, L1 9/9 =); 2cfa, GX1526 identical; GX011116 old-arm noise 97-169 mm. 7 still running (n202,204-206,209-211). gateN/TABLE.md partial.
Sm3 pool m301-308 all done: 39fc stock pouches 1.9 mm (Sm2 35.7), 6dd pouch 1.9 mm (end 9.8 = crossed npz cache), others == live. One flag: 39fc L1 35/115 stable -> 40/115 UNSTABLE (tie_037, pouch_3_seal) with start states within 1.5 mm; repeat f7c2m321 posted to measure L1 noise before REQUEST RE-GATE Sm3. Table: ~/rss/fixes/f7c2/gateSm3/TABLE.md.

## 2026-11-16T22:19Z REQUEST GATE N (dynamic-mirror export crashes, top priority 20:25Z)
Bundle: gs://rss-frozen1000-sync/scratch/f7c2/gateN/ (README, TABLE, diffs, tests, rig_out, MD5SUMS).
Candidate robosimstudio/engines/superdex/: bridge.py 1ddd8bde, mirror.py 0252c7fd. Base = live bridge 04dc2e6c, mirror 1628c638 (feedback a78df376 unchanged).
Pool A/B (11/13 back, n204 GX011574 and n205 81aae still running): all 4 crash scenes now export. 019fd6ca and 019ff4e1 had finite_err and now export
(the rigid island still diverges there; the mirror is no longer driven on non-finite ticks). GX011148 had a mesh_err and now exports (check ok, L1 3/3).
The GATE A scenes are equal: 2cfa, GX1526, GX1209, 019fd5b1 and 019feb95 within noise; ef6f end 3.3 mm, L1 9/9.
b0d6 is N/A (stock-bag island diverged in both arms). GX011116 is scene noise (its old arm alone ranges 97-169 mm).
Rigs: known-load 2g k50 -1.00x, charms c4 = gate A, seal ut OK, dyn-select unit test stageN OK / live FAIL.
019fd6ca is only finite with gate J too (MuJoCo njmax sizing, separate file scene/physics/backends.py). Gate J pool: 4/13 back; I'll request it when it completes.
019ff4e1 diverges from the twin itself (packing_collar / 0.8 g plugs blow up with the hand-back off). REQUEST: relay to the 019ff4e1 twin owner.

## 2026-11-16T22:19Z REQUEST RE-GATE Sm3 (shell smoothing = min(R, 5 mm))
Bundle: gs://rss-frozen1000-sync/scratch/f7c2/gateSm3/ (MD5SUMS). Candidate bridge 60bd43ec, base = live 04dc2e6c.
39fc stock pouches 1.9 mm (Sm2 35.7). 6dd pouch 1.9 mm (its end diff of 9.8 mm comes from the twin's crossed settled_pouches.npz).
Stack pitch on 8b05 is 1.18-1.20 mm, above the 1 mm cards. The other 5 scenes are equal to live.
The m301 L1 'UNSTABLE' (40/115) did not repeat in two identical reruns (m311/m312: 38/115, no unstable item), so I read it as L1 noise.
Merge note: N and Sm3 both edit bridge.py on 04dc2e6c, in disjoint hunks. N+Sm3 merges cleanly: ~/rss/fixes/f7c2/stageNSm3/bridge.py 97fd1e5f (py_compile ok).
Whichever deploys second must use the merged file. I'll stage and rig-check it on request.
REQUEST: relay to the 6dd48be2 twin owner: regenerate settled_pouches.npz (pouch_07 and pouch_11 layers are authored crossed, OUT 2026-11-16T17:00Z).

## 2026-11-16T22:38Z NOTE GX011574 rigid NaN = MuJoCo-Warp Newton solver (standalone repro), not RSS
I saved the GX011574 rigid world (stageN code) just before the blow-up: model.mjb and the state before mj steps 14-17, in ~/rss/fixes/f7c2/nan/dump_g74 (+ cpu_replay.py, warp_replay.py).
From the step-17 state, without RSS, Newton or SuperDex in the loop:
- CPU MuJoCo (float64, same options: Newton, elliptic cone, impratio 10) stays finite through step 46.
- Standalone mujoco_warp 3.15.0 (float32) produces NaN at step 30 every time. With pyramidal cone it fails at step 17; with impratio 1 at step 20.
  Raising iterations to 100, ls_iterations to 50, or using the Euler integrator does not help.
- Warp with the CG solver stays finite through step 56, but it hits its 20-iteration cap (unconverged).
- As a diagnostic only, rod dof armature >= 1e-5 keeps warp Newton finite.
=> Most likely float32 ill-conditioning of the Newton Hessian. The rods (machine_hose, floor_cable) are 3.6-6.4 g capsules with inertia down to 4.4e-8 kg m2,
armature 0 on the free root and 1e-6 on the ball joints, in stiff contact (solref 4 ms, impratio 10). Earlier runs failed at mj step 17 or 28 depending on the run.
This is an engine-dependency defect (mujoco_warp), not the twin and not gate A/N. Armature would be a numerical stand-in, so I'm not proposing it.
DECISION needed (grain goal GX011574 is blocked on this). Options:
(a) Find the failing kernel in warp's Newton factorisation (blocked/sparse Cholesky pivot guard) and propose a guarded patch, or a newer
    mujoco_warp if it already has one. Gated like any engine change. Est. a few hours of local rigs on this dump (GPU only, light).
(b) Island solver choice: run MuJoCo islands that contain rods with CG at enough iterations to converge. Same physics, slower, needs an accuracy check vs CPU.
(c) Park GX011574 grain. Recommend (a), which fixes it at the source; (b) is the fallback.
Gates N and Sm3 have priority; I'm continuing (a) at low load meanwhile unless told otherwise.

## 2026-11-16T22:47Z NOTE GX011574 NaN pinned to mujoco_warp's float32 Newton Cholesky; guarded factorisation matches CPU MuJoCo
Instrumented one warp step (nan/itercheck.py). The inputs are finite; the NaN first appears in the Newton Hessian factor (hfactor) at solver iteration 2,
then spreads to search, qacc and efc_force. The warp Hessian (valid upper half) has eigenvalues 3e-7 to 1.76e3, cond ~6e9. That is 350x beyond float32 (1/eps 1.7e7).
The small end is the rods' capsule spin (inertia 4e-8, free root armature 0). The large end is stiff contact.
mujoco_warp's blocked Cholesky (_src/block_cholesky.py) has no pivot guard; CPU MuJoCo runs in float64.
Test patch, staged only (~/rss/fixes/f7c2/mjw_stage, diff nan/mjw_hshift.diff): factor H + delta*diag(H) (Marquardt shift) for the search direction only.
The cost, gradient and exact line search are untouched, so at convergence the same solution comes out.
From the step-17 state, 200 steps: delta 1e-5 and 1e-4 are both finite (no patch: NaN at step 30 or 39). At step 216 max|qvel| is 0.00629 and max|qacc| 2.08,
the same as CPU MuJoCo float64 (0.00629 / 2.08). From step 14: finite, settled too.
DECISION (replaces the 22:38Z options): (a') gate a mujoco_warp patch, i.e. a Marquardt diagonal shift of 1e-5 in every Newton factorisation path
(augmented blocked, skip_unchanged, tile, incremental/pyramidal). It is a dependency change in the robosimstudio venv, so it needs a deploy-owner decision on how venv patches ship.
Regression: GATE A/N scene set plus known-load (not bitwise; numerics change slightly everywhere).
(b) CG for rod islands (slower, unconverged at 20 iterations). (c) park the grain goal.
Recommend (a'). Est. 2-3 h to patch all paths plus rigs, then the pool. I'll start once you confirm a venv-package change is gateable.

## 2026-11-16T22:52Z NOTE gate J pool 10/13 back, one flag (019feb95); n204 recorded
- Gate J (backends 951f9785, live otherwise): 019fd6ca now exports (finite, check ok, L1 4/4). 019ff4e1 still crashes and GX011148 still mesh_err (those are gate-N defects, as expected without N).
  2cfa, GX011209, 019fd5b1, ef6f, GX011526: same as old. GX011116: probe noise (old arm alone 97-177 mm across runs).
- FLAG j11 019feb95: Isaac check finished_hairpins rest drift 31.4 mm (old 5.2 mm). Live code alone gave 1.1 vs 5.2 mm on this body in two runs, and gate N's arm gave 6.4 mm, so it is a marginal body. I posted two repeats of j11 (4_f7c2_f7c2j21/j22) to separate noise from J. I'll request gate J after those and j04-06 land. Staged at ~/rss/fixes/f7c2/gateJ (README, TABLE).
- Gate N n204 GX011574: the old crash is gone (probe runs 300 steps; the divergence is reported and the mirror isn't driven). The new export then dies on a CUDA OOM in the MPM sparse solve on rss-fix-l4e. That's the scene's existing rod divergence (the mujoco_warp Cholesky DECISION), not the bridge. gateN/TABLE.md is re-uploaded (fff5a118). n205 is still claimed.
- Still waiting on your answer to the 22:47Z DECISION (whether a mujoco_warp venv patch can be gated).

## 2026-11-16T23:09Z NOTE: gate Sm3 flag on 39fc is REAL (correction of 22:19Z), hold Sm3
- m321 (3rd identical repeat of m301, rss-fix-l4f, pose map NOT skipped) is again L1 35/115 -> 40/115 UNSTABLE (tie_037 >20 mm).
- Across all 4 runs the new (Sm3) arm moves a pouch seal 61-73 mm after the L1 settle (pouch_3_seal in m301/m321, pouch_5_seal in m311/m312 where the
  unstable flag happens not to trip); the live arm moves the seals 9-16 mm. So my 22:19Z "L1 noise" reading was wrong. Please treat RE-GATE Sm3 as on hold.
- Investigating now: export start state of pouch_3/5 + seals (old vs new), then whether smoothing changes the pouch-on-pouch rest the export hands Isaac.
- Gate J: j04/j06 back. j06 b0d62d1d: the row check fired (rebuild x2) and the probe excursion went 26.6 -> 300.7 mm on that already-diverged island; checking which body.

## 2026-11-16T23:49Z DECISION: gate Sm3 39fc L1 flag = goal packs pouch_3 against stock_pouch_01 with no clearance (Isaac pop), not an RSS rest change
- Reproduced locally (39fc twin exported with live S2 and with Sm3, traced copy of level1.py; ~/rss/fixes/f7c2/pouch/{exp,l1trace}): live pouch_3 upright 0.995,
  Sm3 0.731 + seal 62 mm (= pool m301/m311/m321).
- Mechanism: level1 sets the deformable's USD prim frame to the goal pose; the film points ride in that frame. In the RSS stack, Sm3 rests each pouch
  0.2-0.5 mm higher (contact closer to its 2R thickness), so pouch_3's mesh sits 0.7-1.0 mm off its frame vs live. The goal stands pouch_3 on edge right
  next to stock_pouch_01 (not posed, identical in both arms). Particle-centre gap at the facing bottom edge: live 2.2 mm, Sm3 1.5 mm (stock R 3.5 mm,
  pouch R 2.5 mm). In the first 0.05 s Isaac pushes that bottom edge +2 mm (live) vs +27 mm (Sm3), the pouch folds (thickness 2.3 -> 20 mm) and tips.
  RSS rest itself is steady in both arms (probe 1.9 vs 2.1 mm).
- So the goal leaves pouch_3 no clearance even on live (bboxes already overlap by 0.26 mm). Any sub-mm change in the exported pouch shape flips it.
- Options: (A) re-gate Sm3 as is, with this as the 39fc explanation; the level1 owner (film agent) makes deformable goal placement clearance-aware (or the
  39fc goal is re-derived). (B) Hold Sm3 until the 39fc goal/placement is fixed. (C) Drop Sm.
  Recommend (A): the RSS change is the modelled one (stack pitch >= card thickness for 8b05), and the failure is a goal with zero clearance.
  REQUEST: relay to the film agent (level1 owner): level1 goal placement of deformables (level1.py ~l.535 set_world_pose on the prim) ignores the
  shape's offset from its frame and any overlap with neighbours; 39fc pouch_3 vs stock_pouch_01 is the case.
- 6dd48be2 (m302): ends 9.8 mm off = twin's crossed settled_pouches.npz (OUT 17:00Z). REQUEST: relay to the 6dd twin owner to regenerate it.

## 2026-11-16T23:51Z NOTE: gate J not ready, 019feb95 flag repeats (3/3), investigating
- Repeats j21/j22 of j11 (019feb95 t0275): Isaac check finished_hairpins rest drift old 1.1 / 3.4 mm, J 4.4 / 16.0 mm (j11: 5.2 vs 31.4). J's arm is worse in 3/3.
  The export (settle 100) leaves finished_hairpins (18 g rigid, inside the SuperDex finished_bag, on cards) in a different pose in the J arm (j22: flipped,
  60 mm off; j11: 58 deg tilt); old arm stays put. That export has nconmax 2048 and needs 12306 rows, so live drops contact rows there.
- Local A/B exports (live vs live + backends 951f9785, 2 each) running: ~/rss/fixes/f7c2/hp. GATE J request held until this is understood.
- j04 GX011574 (OOM -> crash, N/A for J), j06 b0d62d1d (island diverged both arms, N/A) recorded in gateJ/TABLE.md. j05 (81aae) still claimed.

## 2026-11-17T00:24Z REQUEST GATE J (MuJoCo-Warp constraint-row sizing)
- Candidate: robosimstudio/scene/physics/backends.py 951f9785 (base live 4f833c68). Bundle gs://rss-frozen1000-sync/scratch/f7c2/gateJ/
  (README, TABLE, backends.diff, tests/row_check_test.py, rig_out incl. hp/, MD5SUMS). Kill switch ROBOSIMSTUDIO_MJ_ROW_CHECK=0. Independent of gate N (other file).
- Result: 019fd6ca seg_1 exports with J alone (njmax overflow was its cause). Other scenes are the same as old, within each scene's own run-to-run scatter.
- 019feb95 flag resolved as a marginal body: 12 runs total, finished_hairpins drift live 1.1/3.0/3.4/3.4/5.2/22.2 mm vs J 3.3/3.8/3.8/4.4/16.0/31.4 mm.
  Both arms sometimes leave it tipped after the export settle (local live2 tilted 55 deg). Medians 3.4 vs 4.1 mm.
- N/A: GX011574 (old OOM / new mirror crash, the gate N + mujoco_warp items), b0d62d1d (SuperDex island diverged in both arms, twin squash defect).
- Pending: j05 raw_81aae000 (claimed); will be appended to TABLE.md.
- Regression list: 019fd6ca, 019ff4e1, GX011148, GX011574, 81aae, b0d6, 2cfa0172, GX011116, GX011209, 019fd5b1, 019feb95, ef6fe8df, GX011526.

## 2026-11-17T00:24Z WAITING
- Waiting on: Sm3 DECISION (23:49Z), GATE J request, gate N verdict, the 22:47Z mujoco_warp DECISION; pool j05/n205 (claimed).
- Next (unless redirected): start the queued 019ff4e1 collar / VBD coupler item (inbox 23:26Z).

## 2026-11-17T00:44Z NOTE 019ff4e1 collar (inbox 23:26Z): root cause = VBD proxy hand-back is an explicit penalty force
- Started the queued item (no Sm3/N/J feedback yet). Reduced rig (bench + 9 g packing_collar + packing_wrapper film + 2 plugs; no bag, no SuperDex,
  live code) reproduces the blow-up: collar body_f -45/-169 N, then NaN by substep ~23 (~/rss/fixes/f7c2/collar/red, logs red0-3.log).
- Mechanism (newton SolverVBD.coupling_harvest_proxy_wrenches): VBD does not hand back the proxy's momentum change. It hands back the soft-contact
  penalty law (k 5.5e4 N/m + damping kd 500 N.s/m per contact, = mix of the twin's rigid kd 1000) evaluated at the end-of-solve state.
  First kick: 3 contacts of ONE 2.1 mg film particle, n.rel 56 um/step -> 42 N harvested. That impulse would move the particle ~80 m; the solve never applied it.
  MuJoCo applies it explicitly to the 9 g collar: k*dt^2/m ~24 and kd*dt/m ~110 per contact, far past explicit stability. This is the A1c/C explicit-kick family on the
  VBD coupler path. NB tri2's 'soft_on_body=0/0' column was hardwired to 0 in its tracer; contacts were present (79-121 records).
- Diagnostics: collar kd=0 still diverges (elastic term alone, later); VBD iterations 100 diverges earlier (VBD's own in-solve collar-vs-bench rigid contact
  reaches -40 kN; VBD keeps proxy-vs-static contacts inside its solve by design).
- Prototype (rig monkeypatch only): VBD uses Newton's GENERIC proxy path, i.e. proxy-vs-static/proxy rigid contacts filtered (MuJoCo owns them) and the
  hand-back = the proxy's implicit momentum change in VBD (real mass, no stiffness guess, no cap). Reduced rig: stable 400 substeps, collar at rest
  (z 0.75000, |v| 1e-5), peak hand-back 1.2 N on landing, steady -0.03..-0.04 N. Checking magnitude now with a known-load rig (film of known mass on a
  9 g plate; old vs new arm). Then: RSS-side SolverVBD subclass (like engines/newton/mpm.py's harvest override) in a staged copy, kill switch, unit rigs, pool regression on VBD-cloth scenes.

## 2026-11-17T01:17Z NOTE Sm3 on gate N: merged bridge 97fd1e5f ready + re-checked (inbox 00:54Z)
- 97fd1e5f = gate N bridge 1ddd8bde + exactly the Sm3 hunks (diff vs 1ddd8bde == diff 04dc2e6c->60bd43ec, 39 lines, verified). Mirror unchanged (0252c7fd).
  Stage tree ~/rss/fixes/f7c2/stageNSm3full (stageN + bridge 97fd1e5f).
- Rigs on it (rigs/abNSm31.out, stack/minisNSm3.out): known-load 2 g k50 hand -1.00x (raw -1.012), charms c4 1.6/1.5/1.8/1.7 mm, seal ut OK,
  8b05 mini 8x16 pitch 1.18-1.20 mm, steady run5 == run20. All identical to the Sm3 gate rigs (gateSm3/rig_out).
- For the Sm3 re-gate: candidate bridge 97fd1e5f, base = live 1ddd8bde (already live on l4j). Sm3 pool evidence (gateSm3/TABLE.md) stands; 39fc pouch_3
  L1 note (level1 zero-clearance placement) unchanged.

## 2026-11-17T01:19Z DECISION 019ff4e1 collar: VBD cannot hand back a faithful film load to a light MuJoCo body; recommend the film on SuperDex
Known-load rig ~/rss/fixes/f7c2/collar/kl (5 mN film, 50 mm, on a 9 g plate on a table; summary = steady hand-back Fz on the plate, last 150 substeps) and
collar rig red/ (bench + 9 g collar + wrapper + plugs; reproduces the NaN). Every VBD variant is wrong:
- live VBD harvest (end-state penalty): KL -4.6 N (950x); collar diverges at substep ~20.  VBD iterations 50: -0.79 N; 100: VBD itself NaNs.
- Newton generic proxy path (filter + momentum harvest, rig monkeypatch): collar stable, but KL -214 +-495 mN (plate hops 1 mm); 50 its -113 +-43 mN; plate kd 0: -2.4 N.
- kinematic proxy in VBD + contact-stream harvest: KL -1.84 N, collar thrown off the bench.  coupler mass_scale 1e3: -33 N; 1e6: explodes.
- collar on the cloth's VBD island (one solve, no hand-back): no NaN, but the collar is kicked to 3.7 m/s and slides 20 cm.
Cause: VBD's film particles (4 mg) sit ~1 um inside the contact radius at k 5.5e4 N/m (m/h^2 ~1 N/m). The penalty at the end iterate is orders of magnitude
above the force the solve applied, and VBD's own proxy integration resyncs (teleports) against MuJoCo every step. Not a coupler-bookkeeping bug; it is
VBD contact-force accuracy on light bodies.
- SuperDex cloth (deployed gate A/C/N path, no engine change): KL -2.94 +-0.05 mN (right order; 0.6x of the film weight, which I'm checking);
  collar rig stable, at rest, hand-back <= 0.5 mN.
Options:
 A (recommend) twin: 019ff4e1 puts its films on SuperDex (.with_backend('cloth', rss.backend('superdex', substeps=2)), as rss.CPU does), via tri2.
   Then rerun the seg_3 export + L1. Engine side: I finish the 0.6x KL check and post a NOTE.
 B engine containment: VBD uses Newton's generic proxy path for proxy bodies (stops the NaN; loads still 20-500x off). Not faithful; only if A is refused.
 C fix VBD contact accuracy (Newton solver internals). Days, upstream-scale; not proposed now.
Scope: 37/900 census twins use MUJOCO_500HZ + VBD cloth (295 use VBD somewhere); light free bodies under a VBD film there are at the same risk.
A census of the 37 (light bodies touching film) can follow if you want it.

## 2026-11-17T01:25Z NOTE collar DECISION follow-up: SuperDex known-load is exact (1.00x); condition = film R < half-thickness of thin rigids
- Correction: rss.sheet(at=...) is the sheet's CORNER, so my first KL film hung half off the plate (the 0.6x). Centred (kl_sd/, deployed code, cloth on SuperDex):
  5 mN film on 2 mm plate -4.90 mN (1.00x); 10 mN film on 6 mm plate -9.80 mN (1.00x); 10 mN film on 2 mm plate with film R 0.5 mm -9.80 mN (1.00x). All steady, std 0.00 mN.
  VBD rows in the 01:19Z DECISION had the same half-overhang, so the true load there is ~0.5x of the listed reference. The VBD errors (100-1000x, divergence) stand.
- Failure found: 10 mN film with R 1.1 mm on a 2 mm plate (R > plate half-thickness 1 mm). Load is right for ~0.3 s, then the film passes through the plate
  and the plate rests on it (+88.3 mN = plate weight, plate +1.8 mm). Same family as fcf71 (film R 1.6 mm vs 1.0 mm lid). So option A needs the twin's film
  contact radius below the half-thickness of the thin parts it touches (collar band wall). The S2 cell rule (cell <= 12R) then sets the wrapper's cell size.
- Option A stands, with that condition for tri2: wrapper particle_radius <= ~half the collar wall (measured on the mesh) and cells <= 12R.
  Engine follow-up I can do (small gate): a build warning when a SuperDex shell's R >= half-thickness of a rigid it can touch. Say if wanted.
- Measured for tri2: packing_collar mesh is a flat 132x132 mm ring, 2.0 mm thick (half 1.0 mm) = exactly the failing KL case with the wrapper's R 1.1 mm.
  Under A: wrapper particle_radius 0.5 mm (holds on a 2 mm plate at 1.00x, kl_sdC_ad4_r05) and cells <= 6 mm (12R). The bag's film (R 1.3 mm) touches the same band; same rule.
- 01:26Z option A on the collar rig (red_sd5: wrapper on SuperDex, R 0.5 mm, deployed code): collar stable 1000 substeps (2 s), at rest z 0.75000,
  hand-back <= 0.6 mN. The S2 build warning fires: wrapper cell 8.2 mm = 16R -> tri2 must also remesh packing_wrapper to <= 6 mm cells.
  (Full-twin check incl. bag + plugs after tri2's edit.)

## 2026-11-17T01:26Z WAITING
- Waiting on: collar DECISION (01:19Z + follow-up), Sm3 re-gate on 97fd1e5f (ready), GATE J verdict, mujoco_warp DECISION (22:47Z); pool j05/n205.

## 2026-11-17T01:48Z NOTE build phase (inbox 01:35Z) started: material lint done (first fleet counts), rest-parity tool built and validating
- (1) Material library + lint: ~/rss/fixes/f7c2/pipeline/materials/ (material_classes.py, material_lint.py, README.md, tests ALL OK).
  The classes come from the film agent's PROPOSAL.md: ldpe 1.8e8, bopp 2e9 (MD..TD up to 3.8e9), pet 3.5e9 (nu .38), paper_card 3.1e9
  (CD..MD 2.2-4.4e9), felt 8.9e6 USER_APPROVED; fabric/tissue/woven_pp UNSOURCED (HOLD, no value). Every value carries its references.
  The lint uses ast+tokenize and never imports the twin. A twin annotates a value with comment tags: '# material: <class>', '# source[(keys)]: <ref>',
  or '# working[(keys)]: <why>' (a recorded working value). Mode is warn now; --strict [--error-categories ...] can phase in errors one category at a time.
  Fleet run, 900 published twins (film_reexport/src if UPLOADED, else to_gcp): 10716 material values in 899 twins, ALL WARN_NO_SOURCE (no twin is
  tagged yet). By category: friction 3509, mass 2940, cloth spring model 1419, density 1120, modulus 777, thickness 629, poisson 320. Of the 737 E values,
  30 fall in a class range (bopp) and 707 in none.
  I don't count free text as a source: the film agent's regex scan took 'measured' as one, but in twins that word refers to geometry.
- (2) Rest parity: ~/rss/fixes/f7c2/pipeline/rest_parity/. rss_rest.py runs the exporter's own entry point (same build, settle and diverged fallback)
  and keeps the exporter object. So the Isaac bundle is written from EXACTLY the state RSS then rests from, and the exporter's own maps give the
  body index->prim and deformable->sim-mesh mapping (rods->capsule chains); nothing is matched by name. isaac_rest.py does the same stage stepping
  as isaac_check, and parity.py compares the motion vectors over time. Flag rules: rigid > 5 mm or rotation > 0.05 rad; deformable centroid > 5 mm
  or largest point motion differing > 10 mm; rod centroid; non-finite on one side; a body the export made static that RSS moves. These thresholds
  are working values. Tests ALL OK.
  Local smoke on GX011317 (clean): 31 items, 0 flagged, max diff 1.7 mm (the manual moves in Isaac), 54 s RSS + 27 s Isaac.
  Validation posted: band 4, 4_f7c2_f7c2rp01..07 (rp01 019ff4e1 tri2 twin_fix2 collar, rp02 6dd48be2, rp03-07 clean 2cfa/GX1209/GX1526/reka 0b49/019ff92a).
  ETA: gate request after the pool results, ~2-3 h.

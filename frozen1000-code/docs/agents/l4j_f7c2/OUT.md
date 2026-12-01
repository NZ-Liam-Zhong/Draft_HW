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

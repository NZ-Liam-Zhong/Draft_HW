# l2op bag test (object-level, no robot) - spike 2026-11-18, routine v2 9730b2eb
Pool job: bag_queue.sh [-p 3] [-R 3] <sid>:<bag>:<item>:<open|insert>  -> bag_job.sh (toolkit LATEST, released source via mact_source,
spec bag_spec.py + mouth.py, R runs of level2_bag.py --pre-attach bag_pins.py --routine bag_routine.py, f7c l1_precheck v0.7 on the
final state -> FILM_IN_RIGID, bag_summary.py -> RESULT.md). Out: jobpool/out/l2op/bag_<sid>_<mode>_<tk6>_<routine6>_R<n>/.
open: 2 kinematic pins on the mouth lips (vtx attachments); top lip lifted to 80 mm; aperture, stretch, spring-back after release.
insert (v2): flat bags lift the bottom lip 6 mm, item enters 4 mm above it; transit = oriented item box, direct / up-over / detour
ring / slide-out, no route -> NO_TRANSIT; push cap = m(g+2) + E*t*0.10*item width (bag film material), TIGHT if resist > film10;
bottom lip put back before pins release; scene's own L1 checks measured. Tests: none offline (Isaac only); validated on the pool
(3 spike scenes R3). pilot list: specs/pilot10.txt.

## v2.1 (2026-11-18 s406)
- bag_spec.py: when a twin body name is not a prim name in the release usda (kit exports name the body after its
  asset root, e.g. 449cf569 backing_card_1 -> /root/Objects/Object), resolve it via twin scene.py rss.body(asset=...)
  : the one rigid body whose non-material children equal the asset root's; spec records item_prim_from. None -> NO_PRIM.
- bag_routine.py: on NO_TRANSIT, R['transit_block'] lists the colliders hit at start+12 mm, high above start,
  high above the mouth, pre_hi, pre (diagnosis only; behaviour unchanged).

## v2.2 (2026-11-18 23:5xZ, l2op s410)
- bag_spec.py b220648e: item rotation fix: USD row-vector matrix rows were passed to scipy as a column rotation (inverse
  quaternion for yawed items). item_start.q / interior-point target.q now correct (transit box orientation was mirrored).
- bag_routine.py 014d0b24: diag per insert sample: item_p_mm + under_target_drift_mm (bottom-film points that started
  within 25 mm of the target, below it: mean drift along inward / n) -> does the item drag the bottom film away
  (019fe1eb pouch: film below the item disappears mid-insert, item ends under the film).

v2.3 (s414, 2026-11-19): bag_spec writes item_rigid (RigidBodyAPI and not under /root/Deformables); bag_job.sh insert mode
FAILS fast with 'ITEM_NOT_RIGID' for deformable items (film cards, bands) = tool scope, not a scene result
(GX011138 instruction_card stalled at 0 %). bag_job.sh retries the goal.json fetch (019fe1eb lost it once under host load).

v2.5 (s419, 2026-11-19 02:1xZ):
- bag_spec.py: targets WITHOUT a goal pose (bag interior point) used to keep the item's start orientation. If the item is
  wider across the mouth than the mouth (minus 10 mm), it is now yawed about the bag normal to its narrowest across-mouth
  extent that also fits 0.9 x bag depth (narrow end first); logged in target_from; pre-pose/entry extents use the yawed
  orientation. Case: 6dd5c6df mailer_07:carton_04, 254 mm across vs 244 mm mouth -> STALL at 24-29 % of the insert
  leg 3/3 (13 N contact, cap 237 N not reached); now yawed 65 deg -> 78 mm across. Goal-pose (Kabsch) targets unchanged.

v2.4 (s416, 2026-11-19 01:2xZ):
- bag_routine.py: side neighbours the item touches at its start pose (inside the 3 mm transit box margin; rows of
  wallets / cartons side by side) are tolerated on the VERTICAL lift-off leg only (R start_contacts_tolerated_on_lift);
  all other legs still checked. Was NO_TRANSIT at start+12 mm on c06c78 wallet_01/03 and 6dd5c6df carton_04 (AABBs side
  by side, not stacked).
- bag_spec.py: covered_by (rigid bodies above the item's centre over >30 % of its footprint), item_requested, item_pick;
  a covered item is swapped for an uncovered sibling that a task check puts in the SAME bag, else reported.
- bag_job.sh: insert mode fails fast 'ITEM_COVERED' (c06c78 wallet_08 under wallet_04 -> test mailer_04:wallet_04);
  kit releases without fr_l1_goal (older VERIFY.json, de811901) use the Level 1 goal from
  from_gcp/doability_level1/<sid>/doability/goal.json (goal_from.txt); goal film files keep their subdir
  (fb51a9f7 tools/bag_1_goal.npy).

v2.6 (s429, 2026-11-19 04:4xZ) bag_routine.py 65c00100:
- insert: close the mouth before letting go: top pin back to its home at 10 mm/s, settle 1 s, then release the pins.
  019fe1eb blue_pouch:blue_file (014d0b R3, 0/3 contained): item reached the interior target (2-3 mm) and stayed there, but
  releasing the top pin while 25 mm up shot the whole pouch ~155 mm along -inward at ~1 m/s (pin vtx err 52 mm in 52 ms),
  leaving the item on the table (film box y -.19..-.03 = translated, not flipped). bag_spec inward sign is correct.
- new diag: checks_held_open (scene checks measured while the mouth is held open), checks_before_release (after closing),
  pin_vtx_speed_before_release_mps; appended to verdict_line as '| v2.6 containment held_open [..] closed [..] pin_vtx_speed'.

v2.7 (s433, 2026-11-19 05:5xZ) bag_routine.py e783cff3 (on 65c00100):
  019fe1eb diagnosis (v2.6 r1/r2 samples): opening the mouth (top pin 25+ mm, bottom 6 mm) slid the pouch body 40-57 mm toward the
  pinned mouth and buckled the bottom film under the target 15-25 mm up, BEFORE the item moved; the item then drove to the world-fixed
  spec target and ended with film only above it (grader pocket n_film_neg 0). r1 end state: the bottom layer lies over the top layer.
  Fix: retarget() just before the insert leg. Each film particle gets a LAYER (mesh graph distance to the top vs bottom lip); the target
  moves in-plane with the bottom-layer particles that started under it, and along n it goes mid-way between the two layers there if the
  gap fits the item + 2 mm, else 1 mm above the lower layer + half the item (the item lifts the upper one). Layer order is not assumed
  (layers_crossed flag). R["retarget"] + '| v2.7 retarget {...}' in verdict_line. BAG_NO_RETARGET=1 restores v2.6 behaviour.
  Offline test (019fe1eb start shape): layers 286/516, 53/52 particles near target, start target moved 0.9 mm; on r1's final film:
  shift -50.5 mm inward, layers_crossed, mid rule.

## v2.8 (s436, 2026-11-19): body pin
bag_spec adds lips.body = film vertices in the last 12 mm (widened to 20/30/50 mm until >= 6) of the pocket along
inward, mouth loop excluded (the sealed end). bag_pins ties them to a 3rd kinematic pin that never moves (a hand
pressing the far end down). Reason: on 019fe1eb (v2.7 bag27) the mouth lift dragged the pouch body 52-145 mm toward
the pinned mouth (retarget shift), held_open containment 0 in 2/3, and r1 was contained while held but the pouch
slid off the item after release (final 280 mm). Insert: lip pins released first, body held through the 2 s settle
(checks_body_held), then body released + 1 s settle; final checks after that. Open mode releases all pins together.

## v2.9 (s442, 2026-11-19): integral push up to F_CAP before STALL
bag29 (v2.8) stalls were a DRIVE limit, not the push limit: the dead-beat velocity servo f = m (vdes - v)/DT * 0.5 tops out
at ~m*vdes/(2 DT) when the item is blocked (6dd5c6df carton 16.0-16.5 N at 6 % of the leg, cap 237 N; 019fe1f5 nail file
~1 N, cap film10). drive_leg now adds an integral term on the position error (KI = F_CAP / (0.03 m * T_RAMP), integrates
while |err| > 5 mm, decays otherwise, anti-windup |I| <= F_CAP; total |F| still capped at F_CAP). STALL needs
|err| > 30 mm for stall_s + T_RAMP (default 1 + 2 s; BAG_T_RAMP env). The STALL event prints push, integral and cap;
R["drive"]["peak_integral_N"]. A blocked item therefore reaches F_CAP before STALL, so STALL at cap = TIGHT (a real push limit).

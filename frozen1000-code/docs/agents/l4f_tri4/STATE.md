# tri4 STATE (session 1, 2026-11-15)
inbox: empty
## List (11 rows assign=tri4 in notvalid58_v2.tsv)
SKIP (live claim): 39fc7ea2 (fg1 staging + claims_kit kit:20261115T173229Z rss-pool-s8); 85eb8669 (tri1 staging __tri1);
  openaoe t0193 (tri3 staging __tri3)
MINE: 535f7809(check_defect) | 898c69ae, GX011440, 00be8c5b, fcf71dbd (not_shown) | b646bcb9, GX011112 (scene_defect) | 0ebed0ea (no L1 result)
## Progress
- 535f7809: NOT mine in practice: tri1 tends it (VERIFY coverage audit 16:07Z); L1 passes; blocker = shipped BENCHMARK_STATUS not_ready (coordinator). Noted, skipped.
- 18:5xZ posted pool jobs (prio 4, inputs gs jobpool/inputs/tri4/<job>/, builder in agents/tri4/jobs/, run_pk.sh):
  pk_gx1440 (GX011440: fixer6b goal standalone L1 on live bundle 506dbb57 + isaac_pack re-pack w/ fixer6b cfg + L1x2)
  pk_fcf71 (fcf71dbd: isaac_pack from L1-agent goal cc376c5c on bundle 476967a4 + L1x2)
  pk_00be8 (00be8c5b: isaac_pack from L1-agent goal 0383bea0 on bundle 6f326862 + L1x2)
  results: gs jobpool/out/tri4/<job>/RESULT.md
- b646bcb9: staged fix (fixer2, eval pkg, scene a6724cd9 + goal_used a9e28a69, 18/18 before) never release-requested; L1 agent (11/14) said
  SCENE DEFECT (6 parts don't fit) but ran its own goals on the SAME staged scene; the staged goal fits (21 mm pitch, overlap query clean).
  Job rv_b646 (L1 x2 live graders) posted. If PASS: VERIFY addendum + REQUEST RELEASE.
- GX011112: twin fix = top adhesion snaps mated q=(1,0,0,0) (top sheet was 0.85 mm inside top flap). Local export (non-Isaac) work/<sid>/isaac_fix
  (usda 94612b24, pinned filmtk 6355aa7e pipe). Goals A (upright, l1agent goal + top backing flipped) and B (on its side; neither backing load-bearing).
  Job l1_gx1112 posted. If OK -> stage fixes_staged/<sid>__tri4 (staged_twin + goal) and publish via kit v7 KIT_POOL=1.
- Helpers: jobs/post.sh <job> <script> <timeout> <purpose>; jobs/run_l1.sh (goals/<g>/goal.json x reps); jobs/run_pk.sh (isaac_pack)
- 18:4xZ b646: staged fixes_staged/eval_1__b646...__tri4 (ACCEPTED, VERIFY live L1 18/18 x2) + REQUEST RELEASE batch 1 in OUT. DONE pending release.
- GX011112: test L1: goal A (upright) top OK, bottom snaps break under load; goal B (on side) 6/6 x2. Staged fixes_staged/<sid>__tri4 (staged_twin, goal B 499aafc6, ACCEPTED).
  Kit published 18:58Z (usda 275c2d29); REQUEST RELEASE batch 2 sent 19:1xZ. DONE pending release.
- GX011440: fixer6b goal (96af7ff2 + npy d953ed75) PASS 15/15 on live bundle 506dbb57 (pk_gx1440 prev_r1); repack gate failed (not needed). l1_gx1440 (x3) posted.
  Staged fixes_staged/<sid>__tri4 (4/4 PASS on 506dbb57); REQUEST RELEASE batch 3 sent. DONE pending release.
- pk_00be8/pk_fcf71: isaac_pack default gate failed (1-3 film pts inside item). Sweep jobs pkv_00be8 / pkv_fcf71 posted (clear 4-6 mm, drape 3-5 s).
- 898c / 0ebed0ea: asked coordinator about ownership (open_list says f7e / tri1 said f7c).
- 19:0xZ 00be8/fcf71: sweep pkv_*: 00be8 gate passes at 4 mm but L1 explodes (bags drift 0.3 m, seal_3 breaks); fcf71 gate fails (box off-centre, 1-7 film pts).
  Precedent f36866f8 (same family; fixer1af, ACCEPTED): seal checks -> level2_checks_fixer2 in task.json (twin_l2) + release_settle 3-6 s.
  Posted pkw_00be8 / pkw_fcf71 (run_pkv2.sh): a_seal_d3 (seals at L1), b_noseal_d3 / c_noseal_d5 (twin_l2). work/mk_twin_l2.py builds twin_l2.
- inbox 18:56Z handled: GX011112 keep (tri2 dropped), bottom-tape item -> f7c later; release requested.
- 19:0xZ 00be8: pkw b_noseal_d3 12/12 x3 (twin_l2 = seal checks -> L2 per precedent). Staged fixes_staged/<sid>__tri4; kit KIT_POOL posted 19:02Z:
  jobpool/out/film/kitpool_61e74e00a2a598187f1d63e3_20261115T190218Z/RESULT.md -> on PUBLISHED: REQUEST RELEASE.
- fcf71: pkw failed: L1-agent goal put bags 1/2 ON the 3 finished packages already in the bin (finished_bag_0 pushed 0.15 m). New layout goal
  (work/<sid>/mk_goal_lay.py -> goal_lay/): bag_0 (.31,.305), bag_1 (.31,.415), bag_2 (.50,.42). Job pkx_fcf71 posted 19:1xZ (same 3 variants).
- 19:17Z fcf71: pkx b_noseal_d3 10/10 x3 (layout fix + seal precedent). Staged fixes_staged/<sid>__tri4; kit posted:
  jobpool/out/film/kitpool_d2ef4d87811873388324f9e9_20261115T191714Z/RESULT.md -> on PUBLISHED: REQUEST RELEASE.
- 19:25Z 00be8 kit FAILED: L1 12/12 but unstable (bag_1 drift p95 3 cm; open seal_1 lip strip creeps). Kit bundle usda == 6f326862 (export identical) -> goal is flaky.
  Posted l1_00be8k (goal 17c1b2f5 x2 more), pky_00be8 (re-pack rs 3-6), pkz_00be8 (rs 6-10). Staging __tri4 has the flaky goal: replace goal files before re-kit.
  Rule for myself: >= 4/4 standalone passes before a kit publish.
## Session 2 (19:43Z-)
- inbox 19:00Z (rescore: b646/GX011440 queued, don't redo), 19:05Z (GX011112 RELEASED), 19:17Z (GX011440 needs level1 block) handled:
  GX011440 VERIFY got top-level level1 block (run_utc 18:59:39Z, goal_npy_md5) -> REQUEST RELEASE batch 3 again 19:47Z.
- 00be8: l1_00be8z (rs6 goal b3c1ebdc) 4/4 + pkz 2/2 -> staging already had it (PENDING_KIT). Kit re-posted 19:45Z:
  jobpool/out/film/kitpool_61e74e00a2a598187f1d63e3_20261115T194507Z/RESULT.md -> on PUBLISHED: VERIFY level1 block + REQUEST RELEASE.
- fcf71: kit job kitpool_d2ef4d87811873388324f9e9_20261115T191714Z claimed (running). Goal only 3 passes (rule says >=4): on PUBLISH ok; if unstable, l1 more.
- 898c: frozen id = eval_1__898c (BENCHMARK_STATUS not_ready, "queued for RSS rebuild = egoinfinity__898c"). So fixing egoinfinity__898c L1 is the route
  (same blocker type as 535f: a not_ready -> rss swap needs the coordinator). f7e only ran fric6/fric8 gate jobs on it (no claim). Bundle = to_gcp/doability
  egoinfinity 53b40713. Job pk_898c posted (isaac_pack L1-agent stack goal; a_live_rs36, b_start_rs610).
- 0ebed0ea: eval_2 (removed from NAS), staging fixes_staged/eval_2__0ebed0ea... (fixer1zb, no ACCEPTED, staged_isaac be259790). Same family as f36866f8.
  work/eval_2__0ebed0ea (twin_l2 task 884021e3). Job pk_0ebed posted (a1 goal; a_seal_d3 / b,c twin_l2). Publishing needs a film src (kit refuses): REQUEST later.
- 20:06Z pk_0ebed FAILED pre-drape: a1 bags overlap (bag_5 tent 1.1 mm from ring_3). work/eval_2__0ebed0ea/mk_goal_grid.py -> 3x3 grid (goal_grid_a1z = a1 heights,
  goal_grid = mesh-max floor + 2 mm). Job pkb_0ebed posted (a_seal_gA, b_noseal_gA, c_noseal_gM, d_seal_gM). Note: BEST = first passing in sorted order (a before b).
- 20:11Z pkb_0ebed: all 4 packs settle fine (rings inside bag interior, drift <=16 mm) but GATE fails: containment(ring_k,bag_k)=0.0 for all 7, film pts inside
  ring hulls 1-5 for some. Gate summary lacks the evaluator 'centre' detail -> diagnostic pkc_0ebed (a,b with --l1-even-if-gate-fails) posted 20:16Z.
- 20:13Z pk_898c: both variants refused pre-drape (beige_pouch_2 tent 1.49 mm from wallet_3, need 2.2; wallet_3 0.0332 tall vs 0.0275). Posted pk2_898c
  (clear 4/6 mm live, 4 mm start rs6-10). NOTE pk_898c ran on rss-fix-l4i (pool runner's pick, not mine) -> reported in OUT.
- 20:16Z pkc_0ebed diag: rings escape the pockets (film counts: both layers on ONE side of each ring centre; film pts inside hulls). Cause: bag cells (10,12)
  = 8.3 mm, R 1.2 mm (R/cell 0.14 < 0.2, kit README rule 1); ring is 5 mm thick. Seals at L1: 7 joint breaks -> precedent (L2) needed anyway.
  Twin fix: work/eval_2__0ebed0ea/twin_fix (twin_l2 + cells (16,20)); local export (GX011112 pinned pipe) -> isaac_fix running (pid in export.pid).
  Next: goal with new mesh (flat rest posed at grid slots) -> pool pack test -> REQUEST film src for kit publish.
- 20:20Z 00be8 kit PUBLISHED (6f326862, kit L1 20:16:20Z PASS); VERIFY level1 + goal_npy_md5 added; REQUEST RELEASE batch 4 sent. DONE pending release.
- 20:27Z 0ebed local export isaac_fix 3ce03648 OK (validation_ok). Goals goal_fix (a1 heights) / goal_fixM (contents max+2mm) via mk_goal_fix.py (flat rest shapes). Job pkd_0ebed posted.
- 20:36Z pkd_0ebed: refined bags help: b_fixM 4/7 pocketed (A: 1/7, ring_4 drifted 0.2 m on low heights), not settled at 6 s. pke_0ebed posted (goalM, rs 6-12, drape 3/5, L1 even if gate fails).
- 20:45Z pk2_898c: pile slumps: other deformables (20 soft packages) move 13-20 cm, wallets drift 11-19 cm + tilt 24-28 deg (live and start modes); a_c4_live 2/3 pocketed. Probe l1_898cp posted (no-load goal with pile start shapes -> pile drift unloaded). If pile slumps unloaded = scene defect (twin pile); else load issue.
## Session 3 (21:13Z-)
- inbox 20:00Z (GX011440 RELEASED), 20:29Z (00be8c5b RELEASED) handled. Done+released: GX011112, GX011440, 00be8c5b. b646 waits on re-score (queued).
- fcf71 kit job still claimed by rss-pool-s3 since 19:22Z (timeout 240 -> 23:22Z). film's queue/6_film_live_d2ef... is from 06:19Z (old, not a claim).
- Waiting: pke_0ebed (claimed s11 20:56Z), l1_898cp (claimed l4 21:11Z).
- 21:2xZ l1_898cp: unloaded pile drift p95 0.6-2.6 cm in 2 s (6 pkgs > 2 cm tol). Posted l1_898cq (same, 6 s) to tell creep vs settle. NOTE 21:35Z posted.
- 21:4xZ pke_0ebed: 5/7 pocketed, stable, no breaks (c_fixM_rs12). ring_3/5 slid out: a1 rings 13-18 mm off bag centre (-x). goal_fixC (mk_goal_centre.py: rings xy -> bag centre). Posted pkf_0ebed (c drape3, d drape5; rs 6-12).
- 21:26Z fcf71 kit FAILED: kit export 601e8a58 != film-out 476967a4 (toolkit 6355aa7e: film E 2.22e8->8e7, jointFriction -> axis friction effort; rigid poses equal). L1 patched 8/10 (ring_1/box_1, box_2/bag_2; bag_2 drift 10 cm). Posted pkk_fcf71 (re-pack goal_lay on the kit export; b d3, c d5, d d3 rs6-10). Then L1 >=4 on 601e8a58 -> re-kit (staging goal must be replaced).
- 21:50Z 898c: l1_898cq 6 s: unloaded pile creeps 2-16 cm (accelerating). REQUEST to coordinator (relay f7c) posted; 898c PARKED.
- 21:45Z pkk_fcf71: gate ok but L1 8/10: ring_1 not in box_1 (ring ends UNDER the case floor: pack lifts case 4.2 mm, ring left behind; old pkx pass was within the 1 mm tol only), box_0/bag_0. 22:0xZ posted pkm_fcf71 (cfg carried ring_k->plastic_box_k, ring at case z+3.3 mm; b d3, c d5, d d5 rs6-10) on kit export 601e8a58.
- 22:0xZ pkf_0ebed: all 7 pocketed now; fails = 1-5 film vertices >1 mm inside ring convex hull (ring_3 d: 13/14; c: ring_2,ring_3). Trying twin_fix2 cells (20,25): local export isaac_fix2 (pid in export2.pid, log export_fix2.log). Next: mk_goal_fix.py on isaac_fix2 + mk_goal_centre -> pack job.
- 22:1xZ isaac_fix2 export d7f270d2 OK (validation_ok). goal_fix2C (mk_goal_fix2.py). Posted pkg_0ebed (c d3, d d5; rs 6-12).
- 22:11Z pkm_fcf71: c_car_d5 10/10 checks but unstable in-session (bag_1 drift 4.6 cm, articulation_2 lid 21 mm); b_car_d3 8/10 (film pts in box 0/2). Posted l1_fcfm (standalone L1 x2 of c5 and b3 on 601e8a58).
- 22:23Z l1_fcfm: c5 9/10 + 10/10 but unstable (bag_1 slides 3.5-8 cm, tilts 25 deg); b3 8/10 x2. Posted pkn_fcf71 (bag_1 -8 mm y; 3 variants).
- 22:38Z pkn_fcf71: 9/10 stable (b) / 8/10; film vertices inside closed cases (2-6), bags tilt. REQUEST relay film 22:45Z (kit E 8e7 vs film-out 2.22e8). fcf71 PARKED.
- 22:41Z pkg_0ebed (20x25): 11/14 x2 (rings under both films / film vertices inside). REQUEST relay film 22:55Z; 0ebed PARKED.
- 22:56Z WAITING posted. Nothing running. Next session: read inbox for answers on 898c (f7c/coordinator), fcf71 (film E), 0ebed (film contact + film src), b646 re-score.
  fcf71 fallback: if film says 2.22e8 right -> re-kit with pkx b_noseal_d3 goal (staging already has it). Don't create DONE (3 scenes open).
## Session 4 (22:42Z-)
- inbox 21:44Z (898c -> f7e, drop) and 22:14Z (after-release list deferred; nothing of mine) handled.
- 0ebed0ea: tri5 holds the claim (21:09Z). Handed over: gs scratch/tri4/0ebed0ea_handover/tri4_0ebed_handover.tgz + REQUEST relay tri5 22:45Z. NOT mine any more.
- Work-stealing check 22:45Z: no unstarted rows left (all RQ / staged / claimed / deferred).
- Open (mine): fcf71dbd (waiting film answer, REQUEST 22:45Z); b646 (re-score). Lesson: always write scratch/triage/claims/<sid>.tri4 before starting.
- WAITING posted 22:47Z. No jobs running.
## Session 5 (22:44Z-)
- inbox 22:44Z handled: fcf71dbd -> tri2/f7c2 (dropped). My staging __tri4: ACCEPTED -> ACCEPTED.withdrawn, STATUS.md 'do not release' + data pointers.
- Work-stealing re-check 22:5xZ: remaining unstaged/unclaimed rows are GX011574 (tri2, needs L2/particle-goal DECISION), 636285ad (human review),
  a738e8db (f7e fric9 job queued), 043c6084 (film). Nothing for me. Only open item: b646 (re-score queued). WAITING posted.
## Session 6 (22:46Z)
- inbox: no new items. b646 still on rescore_queued.tsv (no result yet). No jobs running; WAITING already posted 22:5xZ. Ended session.
## Session 7 (22:57Z-)
- inbox 22:56Z handled: fcf71dbd taken BACK (film agent: E 8e7 is right, kit 601e8a58 right). Claim gs scratch/triage/claims/fcf71dbd...tri4 written.
- Finding: across pkk/pkm/pkn/l1m on 601e8a58 the isaac_pack gate is clean (0 film pts in items at pack end) but the L1 end state has 1-6 film
  vertices INSIDE closed case_0/case_2 (deformable_goal_interpenetration, doab_eval _film_inside_item) -> film passes the case walls during L1 settle.
  Goal re-tuning (clear 3-8 mm, drape 3-5 s, rs 3-10, carried rings, bag_1 shift) never removed it -> minimal repro per coordinator option (2).
- 23:1xZ posted rp_fcf71 (build jobs/build/rp_fcf71, run_rp.sh): arms F full x2, R (one bag/one case, pxr deactivate) x3, R2 (bag_0 only, rigid kept) x2.
  Result: gs jobpool/out/tri4/rp_fcf71/RESULT.md -> post REQUEST relay film/f7c2 with the repro paths.
- Staging __tri4 for fcf71 is ACCEPTED.withdrawn (goal tuned on 476967a4); leave until a 601e8a58 goal passes >=4/4.
- 23:16Z rp_fcf71 DONE: 6 film vertices inside case_0 in ALL 7 runs (F x2, R one-bag/one-case x3, R2 x2), deterministic. REQUEST relay film/f7c2 23:17Z.
  fcf71 PARKED on film-contact. Open: fcf71 (film/f7c2), b646 (re-score). Nothing running.
- 23:18Z WAITING posted; session ended.
## Session 8 (23:17Z)
- inbox: no new items since 22:56Z. b646 still on rescore_queued.tsv; fcf71 parked on film-contact REQUEST 23:17Z. WAITING already posted 23:18Z; nothing running. Ended.
## Session 9 (23:33Z)
- inbox: no new items since 22:56Z. b646 still on rescore_queued.tsv; fcf71 parked (film-contact REQUEST 23:17Z). WAITING already posted 23:18Z; nothing running. Ended.
## Session 10 (23:45Z)
- inbox 23:44Z handled: discriminator rpdump_fcf71_2333 DONE: A6/B6/C11/D6 film vertices in case_0 -> not E, not iterations, not case offsets. NOTE posted 23:47Z. fcf71 stays PARKED on film/f7c2. b646 re-score pending. Nothing running. Ended.
## Session 11 (23:57Z-)
- inbox 23:57Z handled (film: root cause = lid droops ~2.9 deg past hinge lower limit; confirm in my repro). rp_fcf71 has no joint data, so
  posted rh_fcf71 00:0xZ (build jobs/build/rh_fcf71, hingewrap.py around unchanged level1: end-state hinge angle vs lowerLimit; R x2, F x1).
  USD: case hinge lowerLimit 0, goal sets 0 (bundle state 2.55), axis X, drive stiffness 0; clasp = snap mechanism box_clasp_0 (catch=1).
  On result: NOTE/REQUEST relay f7c with numbers.
- 00:1xZ rh_fcf71 DONE: L1 hinge stays at 0.000 (limit); NOT an overrun. My goal writes the lid pose +2.97 deg OPEN (pack end) while joints=0 -> level1 shuts
  the lid at t=0 under film draped for an open lid. Pack (pkn) end lid angles: case_0 2.97, case_1/2 0.5 deg (clasp 'snapped' but lid lifts in the pack).
  NOTE + relay posted 00:2xZ. Posted rj_fcf71 (goal hinge = pack angles, G1/G3 x2; diagnostic). Next: on result, choose fix (re-pack with lid held at 0 / clasp item to f7c).

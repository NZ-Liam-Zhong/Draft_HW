# Evaluator state -- evaluator 2 (successor of a61367a9b91a95434), updated 2026-11-14 ~08:00Z
Owner row in scratchpad/deploy/OWNERS.md: "evaluator 2 ... deploys as --owner evaluator2". Files owned:
isaac_doab/doab_eval.py, level1.py, twin_info.py, measure_start.py (all GATED: deploy needs deploy/tests/<md5>.json).
Previous long-form state: STATE_evaluator.md.bak_0800 (same dir).

## LIVE -- Release Q, deployed 2026-11-14 08:45Z on 10 VMs (gate tests/9aaf819a.json, 123 cases, PASS)
doab_eval 9aaf819a, level1 a7e271c4, twin_info dd087855, measure_start 85838bd0. mech_runtime still b6e9b150 (1zb deploys
10991b7b after L2h mech_prims 90a24824; its gate report tests/10991b7b.json is uploaded). Crease runtime files deployed by 1zb.
rss-fix-l4m UNREACHABLE: still Release N there (doab_eval 7bc4ab57, twin_info 8b7a634c, level1 9df9422c). When back:
twin_info FIRST (--base 8b7a634c -> evr3/relO/twin_info.py), then doab_eval (--base 7bc4ab57 -> evr3/relQ/doab_eval.py),
level1 (--base 9df9422c -> current release level1).
Release content: O = bag_pocket along the bag LAYER axis (twin_info layer_axes/_detail: stock +z, uniform remapped axis,
non_uniform/no_pairs keep +z flagged; unreadable -> Unmeasurable; film SUPPORT keeps spec +z; caches topped up by pass 1).
Q = O + fixer 7c's convexHull film-in-item (hull colliders as their hull; boxes identical) + deformable-item pocket detail
(det.centroid, share_in_film_box) + _reap_group_on_exit (killing level1 kills its pose-map build group; 019fe12e).
level1 a7e271c4 = 9df9422c + fixer 7b's crease hook (apply_before_attach before attach) + refusal if sheets are marked but
crease_runtime is missing. P (944f7f3b) never deployed (folded into Q).
Injected after Q: 0ebed0ea (listed "eval (removed from NAS)" -- needs a re-release), 61ffc4dc. Told 7c, 7b, 1zb.
Gate suite now 124 cases (l4i backups cases.json.bak_pre{O,P,Q,R}). Quarantined: grain_tmpl_EM1-0956.

## NEXT -- Release R (level1 only): VOLBIND (fixer 7d, VM agent on l4k ~/rss/agents/f7d/, OUT.md REQUEST 08:35Z;
## evidence gs://rss-frozen1000-sync/scratch/f7d/; 7d cannot receive messages -- reply via the coordinator)
- level1 38e81019 (evr3/relR/level1.py) = a7e271c4 (crease) + 7d's level1_volbind.diff a5d62cb4 (volume_bind_pose: bind pose =
  rest for every volume TetMesh before attach + in apply_deformable_points; hunk 4 placed by hand after the crease block)
  + my refusal: a volume body SKIPPED (other point mesh under it) whose start extent differs from rest (|s-1|>1e-3) ->
  RuntimeError (PhysX would silently rescale rest + mass).
- Suite case volbind_beam (cases/volbind/volbind_case.py = 7d's repro_min beam, fixed variants bound by the TOOLKIT's
  level1.volume_bind_pose): trial on R: nobind 0.5 / 0.8, bound 0.9999 / 1.0, idempotent, skip flagged. Registered
  (124 cases, LEVEL1 feature volbind, bak_preR). GX011128 goal case NOT added (7d's base/dev fail the same checks; only
  `stable` differs, which compare() does not check).
- Toolkit l4i ~/rss/isaac_doab_relR (= relQ files + level1 38e81019). GATE RUNNING since 08:46Z (relR_gate.sh ->
  compare_relR.log; a duplicate start was killed by PID and restarted once -- check ONE relR_gate.sh). Then deploy level1
  --base a7e271c4; remove ~/rss/doab_level2gap/HOLD after together with 1zb's exporter volbind half (usd_export c0e190c0 diff -> c2b903c0; must be merged with
  fixer 7e's _volume_deformable edit). Also needed (other lanes): level2.py (L2g) and rss_isaac_export/isaac_check.py (1zb)
  call volume_bind_pose before attach for OLD bundles. Re-export list: 7d census/rescaled13.txt (release pipe).

## INCOMING
- 019ff5d7 (fixer 1an, via 1zb): level1 apply_goal must re-seat a goal-"stuck" stick bond (localPositionsSrc1 from the
  goal-pose contact). Agreed in principle; waiting for 1zb's tape export params (bonded particle indices/body?).
- 1zb tape stick_test results (raw_3696cdb0f993, 019fd9b5_seg_2, 019ff5e2_seg_2) -> add as rt cases.

## PROCESS (unchanged)
- Gate on rss-fix-l4i only: BEFORE a gate `touch ~/rss/doab_level2gap/HOLD`, wait until no level2gap/run_gap.py runs and
  the GPU is clear; --jobs 3; remove HOLD after. Fetch l4i cases.json before editing (record runs rewrite it).
- run_suite.py --upload uploads tests/<md5>.json for every toolkit file ONLY on a pass.
- VMs: ssh -o BatchMode=yes <vm>.<zone>.domino-514406 (see deploy/AUTH_WORKAROUND.md); bucket ops only via a VM.
- Re-scores only on NAS-released versions via inject.tsv (`sid<TAB>reason[<TAB>env:K=V ...;minutes:N]`).
  Queue order (coordinator): TARGETED first, then RELEASE_LOG order; screw re-exports arrive as release rows -- never inject them.
- Kill only by PID filtered to my own paths (isaac_doab_rel*, eval2_dbg, relX_gate.sh). Report problems + milestone counts only.

## STATUS / FINDINGS (2026-11-14)
- Release M re-score (49 unique IDs; ev2/mcount.py): at 07:04Z 44 finished -- VALID 22 (17 flipped), NOT_VALID 20 (1 flip
  VALID->NOT SHOWN: GX011138, goal/seal trade-off, fixer 1aa), 2 toolkit-suspect rows (019ffb05 resolved by fixer 1i;
  61ffc4dc -> Q pocket detail), 0 infra; 5 running. 16 of the IDs re-queued as NEW release rows (not M leftovers).
- Screw re-exports (fx1r/reexported_scenes.txt, 189): started (07:04Z: 15 done, 4 running, 9 queued) -- no capacity alert.
- 77a9ce61 (fixer 1aj): verdict (b) -- bottom band links pass THROUGH the bottom film (16 film pts above within r, none
  below within 14 mm; 7.5 mm particle spacing); no evaluator change. Data l4m:~/rss/eval2_dbg/n1_links.json.
- 2dc16d71: Release O fixed the sack pocket; fixer 1ak re-seated rings, staged ACCEPTED (5/5 L1 on O).
- 00be8c5b (coordinator question): live level1 already excludes seal/stick strips from the 20 mm list; its instability
  is cases/rings + bag_3 drift + seal breaks (fixer 3d goal). No evaluator change.
- 019fe12e: not a hang -- uncached pose-map build (2400 s limit) vs 7b's 25-min timeout; orphan fixed in Q (killpg).
- Layer-axis scan of staged twins (l4e/l4d/l4b/l4: ~/rss/eval2_dbg/layer_scan.tsv): remapped bags in 2dc16d71,
  26552dad, b0d62d1d, GX011100, GX011341, 019fdc42, 019ff5d7 -- only 2dc16d71 has containment INTO such a bag.

## Older open items (from evaluator 1)
- Ring material-point pocket fallback (evr3/ring_attempt_doab_eval.py) only if a real case needs it.
- EM1-1444 / 898c69ae injected with long pose-map env; 63eb4b3d, Video_1317 handed to the re-score service.
- Rigid-fallback audit: ~/Desktop/frozen1000_rigid_fallback_audit.csv (A 62 / B 5 / C 4).

## Contacts
fixer 1zb a8ad70a3162e5dbd5 (exporter/mech_runtime owner); 7b a1f0170406004f9d7 (crease); 7c acc7180e2814719e6 (hull);
1ak a5970a00e5cd364ce; 1aj a374baa8c392df21c; 1aa a4d82cc284f7357f7; 6b a7e34e100003c6a3b; L2g aaf61680a6cfa8aa1;
re-score service orchestrator (l1rs/orch.py, laptop) PID 376911. 7d (volbind): id not yet known.
Private debug dirs (mine): ~/rss/eval2_dbg on l4m/l4f/l4e/l4d/l4b/l4; l4i ~/rss/isaac_doab_rel{O,P,Q}.

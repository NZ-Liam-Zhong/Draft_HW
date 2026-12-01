# tri2 STATE (session 1, started 2026-11-14 09:00Z)
## Environment found
- VM 16 cores -> max 4 Isaac jobs; Isaac python ~/rss/isaac/bin/python; L1 runner ~/rss/isaac_doab/level1.py (a7e271c4, deployed 08:46Z),
  doab_eval.py 9aaf819a (08:44Z), measure_start 85838bd0, twin_info dd087855. Toolkit owner: evaluator2 (ledger gs://.../deploy/ledger/).
- Scene bundles: gs://rss-frozen1000-sync/to_gcp/doability/<nas_base>/{isaac,twin} (uploaded 11-13); last L1 agent output
  gs://.../from_gcp/doability_level1/<nas_base>/doability/{goal.json,level1/level1_result.json,DOABILITY_L1.md}.
- Staged fixes: gs://.../fixes_staged/<sid>/{ACCEPTED,FIX.md,DIFF.patch,staged/...}. work/fs_all.txt = full listing.
- Work dir: agents/tri2/work (csvs, listings), runs in agents/tri2/runs/<sid>.
## Triage (58)
(S) ACCEPTED staged fix exists, only needs release / L1 re-score (26): see work/mine_staged.txt
(A) live owner, classify only: f7c film 39fc7ea2 b9f27076 45867f5c 00be8c5b 6899141a 77a9ce61 cb12f671 GX011507;
    f7d volbind GX011127 GX011128; f7e 898c69ae GX011574; human_review 019fd6c0 (also has ACCEPTED fixer1am staged fix)
(B..D) mine: see OUT.md triage table
## Key facts
- Most of my B/C/D scenes have an ACCEPTED film re-export (gs://.../film_reexport/out/<sid>/isaac, not released); fetched to runs/<sid>/isaac_fr.
  Its status l1 results used old doab_eval (55662132) -> re-check with current toolkit. I test fixes on BOTH bundles (isaac = shipped, isaac_fr).
- Scene fixes must re-export with the film pipe exporter (PYTHONPATH=~/rss/film_reexport/pipe..., see film_reexport/tools/fr_one.sh l.196).
## Tooling (agents/tri2/scripts)
- qd.sh queue daemon: reads work/queue.txt lines "<sid> <goal rel to runs/sid> <outname> [twin_dir] [bundle_dir]", slots in work/slots,
  skips start when load>=17. stop: touch work/qd.stop. log work/qd.log. l1run.sh does L1+measure_start into runs/<sid>/<out>/.
- edit_task.py <task.json> <ops.json>: recorded check edits (check_edits_tri2, level2_checks_tri2). mktwin.sh <sid> -> runs/<sid>/twin_fix.
- summ.py <level1_result.json...>
## Fix status (twin_fix = edited task.json; ops in runs/<sid>/ops.json; FIX.md per scene)
DELIVERED to scratch/tri2 + REQUEST RELEASE written (09:4x): GX011103, GX015699, caryx EM1-0310, 019fea70_t0156
DELIVERED, release request NOT yet written: GX011137 (PASS both bundles), GX011212 (PASS both)
Reported resolved-by-film-reexport: ea83fcee, Video_ba0295
Pending runs: GX011477 fix2 (held->L2; checks pass, needs non-degraded name map), Video_74b66f tk1/tk1_fr (level1 carrier
  exclusion in agents/tri2/tk, diff deliver/deploy/level1_carrier.diff), 019fda41 fix1 (scene: snap mated pose, isaac_fix export ok),
  019ff662 fix1 (scene: phone proxies w/ bay recess, rebate, screw holes; screw/battery mated; isaac_fix export ok)
04e8f42b: box floor tweak not enough (0.37 / 0.03 inside): xy/goal issue, investigate (11 min/run) or report
Carrier scan for DEPLOY comparison: work/l1all (background download of from_gcp L1 results), scripts/scan_carrier.py
DECISION/REQUEST to write: R150 (plug retention not modelled), raw_b1c4600e (rod-plug joint not formed by L1 + identity rel_pose
  vs capsule axis; base_fastener passes on film re-export), 8b05e381 (elastic band not exported), 019fd5ca (BagSpec sleeve not
  exported), d69e0064 + raw_81aae (packed-bag family: isaac_pack tool lives on other VMs)
## Running PIDs
- none (qd.sh stopped via work/qd.stop at end of session 2)
## Inbox handled
- 09:47 volbind note (classify volbind-pending, don't fix); 10:25 019feb7b seg_1 extra scene: fetched to runs/<sid>, base0+base0_fr running (10:35)

## Session 2 (10:31Z)
- GX011477: fix3/fix4 'NOT VERIFIED' = twin_fix pose map timed out (900 s retry under load); base twin built in 636 s. Deleted twin_fix/twin_info.json*, fix5 queued 10:32.
- 019feb7b: prev L1 (old) passed with pose map skipped at 240 s; 3600 light bodies -> suspect re-score build timeout.
- 04e8f42b probe1 PID 2097239 (points dump, twin_fix, shipped isaac)
- 10:40 04e8f42b ROOT CAUSE: each tag stack is ONE multi-layer surface-deformable mesh with no physxDeformableBody:selfCollision ->
  layers interpenetrate, stack 14.7->4.1 mm, batches sink to the table (probe1). Floor tweak useless. Testing isaac_sc (selfCollision=1 on
  3 tag meshes, PhysxBaseDeformableBodyAPI) probe_sc. Exporter (film pipe usd_export.py) never writes selfCollision.
- VM slots shared with film_reexport fleet (VM-wide limiter 4). Kill my 019feb7b base0_fr (to not double-build); base0 has L1TO 1500 < PMT 2400.
- bg waits: b0l2htuny (fix5 + 019feb7b base0 done), bvmb16k47 (probe_sc)
- 10:50 04e8f42b: selfCollision probe PASS (1.0/0.993 with floor 0.726). Source twin has cloth particle_enable_self_contact=True (RSS default on);
  exporter drops it. Exporter patch deliver/exporter_selfcoll (base efc627af -> new 52d842ae, diff usd_export_selfcoll.diff).
  Private pipe tk_exp/pipe; scripts/exp.sh now honours PIPE=. Re-export twin_fix -> isaac_fix running (exp.pid). Queued fix2_sc, fix2_fr_sc.
- 11:0x 04e8f42b DELIVERED + REQUEST RELEASE + REQUEST DEPLOY (exporter selfcoll) written. GX011477 DELIVERED + RELEASE written.
  019feb7b: OUT written (PASS here; infra = 14 min job); base1_fr queued (accepted re-export) -> add result to OUT.
- 019feb7b base1_fr PASS (2 min with cached twin_info). OUT written. All brief items done; DONE created. No running PIDs (qd.sh daemon stopped).

## Session 3 (19:02Z) inbox 18:59 (never idle) + 19:01 (exporter selfcoll: rebase on live c3dacc18, test, cloth-family comparison, REQUEST DEPLOY)
- DONE removed. Rebased patch: tk_live/{base (c3dacc18), pipe (c3dacc18+selfcoll = 590d4b00)}; diff deliver/exporter_selfcoll_live/usd_export_selfcoll.diff.
  Rule now per spec: BagSpec -> spec.self_contact (RSS default True); VBD sheets (cloth/paper/tape) -> scene backend particle_enable_self_contact
  for spec.domain/cloth/'*', else True (newton particle_defaults). No twin in live/twins sets either to False.
- Comparison on film composition: tk_live/fp_base = c3dacc18 + film soft_contact.patch (c90c8a24), fp_new = + selfcoll (d55fc648).
  scripts/cmp_one.sh <sid> -> runs/<sid>/cmp/{base,new,l1_base,l1_new,*.log}. List work/cmp_all.txt (16 = 04e8f42b twin_fix + 15 repr. over
  cloth/bag/paper/tape x priority 1/2/3; classes in work/cloth_scan/classes.tsv). xargs -P4 PID in work/cmp.pid (started 19:2xZ).
- 556 film-family scenes; spec classes: cloth-only 125, bag w/o cloth ~89, cloth+bag ~131, paper-only 105, none 45 ...
- 19:25Z load 21 (another agent's level2 job on VM): xargs PID 3176805 sent SIGUSR2 -> P3. summary: scripts/cmp_summ.py $(cat work/cmp_all.txt)
- 19:4xZ d99d2ae: bag rear_sleeve (layers settled 0.1 mm apart) moves 14->50 mm at rest with selfCollision -> patch2: bags EXCLUDED
  (counter bag_self_contact_not_exported). pipe cb476c1d, fp_new b04f5cc6. Stale 'new' runs (env.txt older than work/patch2.stamp)
  re-run by scripts/cmp_rerun_stale.sh (PID 3197860, waits for xargs; done flag work/cmp_rerun.done).
- Test deliver/exporter_selfcoll_live/test_sheet_self_collision.py (expects selfColl on all sheets minus bags).
- 19:53Z 6489ab82 new fail 8/9 (pin_2 0.065 vs <0.06; base 0.058): repeat l1_new_r2/l1_base_r2 PID 3220795
- 20:3xZ goal npy missing in cmp (04e8f42b, fb51a9f7): reruns cmp/l1_{base,new}_{prev,g2} (04e8) and _npy (fb51); 6489 r2: both PASS (pin_2 borderline noise)

## Session 4 (20:32Z) inbox 19:15/19:22 staging
- Load 69 at start (other agents' gsutil swarm + level2); my running: cmp reruns 04e8 l1_base_{prev,g2} (sh 3244159/60), fb51 _npy (sh 3245877).
- scripts/stage.py <sid> <after_run> [--extra][--isaac DIR][--goal][--npy][--usd-export-md5][--note][--upload] -> work/stage/<sid>__tri2,
  fixes_staged/<sid>__tri2/ (dir suffix __tri2: GX011212 and 019fea70 have older non-ACCEPTED dirs). base_twin_scene_sha256 = sha256 runs/<sid>/twin/scene.py.
- STAGED (current toolkit evidence): GX011477 (fix5), 019fda41 (fix1, isaac_fix), 019ff662 (fix1, isaac_fix).
- Re-scoring 6 old-toolkit (a7e271c4) fixes as rs38 via qd.sh (PID in work/qd.pid, slots 2): EM1-0310, 019fea70, GX011137, GX011103, GX011212, GX015699 -> then stage.
- 04e8f42b: stage with cmp/new bundle (deploy-candidate exporter) once l1_new passes, else isaac_fix (52d842ae).
- 20:4xZ rs38 all 6 PASS -> STAGED all 9 (EM1, 019fea70, GX011137, GX011103, GX011212, GX015699 + 3 above). REQUEST RELEASE (9 dirs) written. 04e8 pending.
- REQUEST upload isaac_pack_new.py (31400aa0) written (d69e0064/raw_81aae blocked on it).
- R150 (user-approved): twin_fix/scene.py = rod backend VBD->MuJoCo (ball chain; VBD can't host a weld, REPORT.md) + 5 rss.plug
  unplugged with mated poses (PLUGS dict); task.json ops.json (5 cable distances a=<cable>_edge_body_0). Goal builder
  scripts/mkgoal_r150.py -> goal_fix.json (prev goal + chains draped + plugs plugged). Export exp.sh twin_fix->isaac_fix started 20:44
  (PID in runs/R150/exp.pid). Next: check export mechanisms (plug joints disabled + rel_pose), then L1 goal_fix.json.
- 20:5xZ 04e8 cand (cmp/new) PASS both goals -> STAGED 04e8f42b__tri2; REQUEST DEPLOY exporter selfcoll (444 re-export list) + REQUEST RELEASE 04e8 written.
- R150 fix1 (goal v1): all 10 checks PASS, plugs held, no breaks, but stable=False: cable spans swing (horizontal runs) and
  internal_black_wire falls 0.26 m inside the upright tower (pre-existing: also in base0/prev). v2 goal (hang straight down) -> fix2 queued;
  relax1 (relax_wrap_568.py 8 s, dumps relax1_final_poses.json, PID relax1.pid) -> build v3 goal from relaxed cable/wire poses.
- 21:1xZ R150 fix3 (goal v3 relaxed) PASS 10/10 stable, repeat fix3_r2 same -> STAGED R150__tri2 + REQUEST RELEASE written.
- 21:01Z d69e0064/raw_81aae: found isaac_pack_new.py b03982aa (older than live 31400aa0) at gs film_reexport/fixer1g/_work/code/;
  copy scripts/pack/isaac_pack_b03982aa.py; running pack1 on isaac_fr with prev goal (PIDs runs/<sid>/pack1.pid). L1 inside is the live toolkit.
- d69e0064 pack runs (runs/<sid>/packN): pack1 no bag poses -> items outside; pack2 bag poses (Kabsch start->prev goal npy, pack_cfg1.json,
  pouch_05/06 +20 mm) but prev goal's seal-strip poses double-moved -> bags flung. pack3 = goal_in_nostrips.json (no strip poses, no
  deformable_points) + cfg1: GATE PASS, L1 28/30 stable (refill_09/10 sank through stacked pouch_05 films). pack4 = cfg2 (stacked pouches'
  items swapped across so thin refills lie over the holder below) running.
- raw_81aae: upright pouch against box; tool refuses non-up bags; prior fixer: L1 cannot certify -> leave classified (report).
- 21:4xZ d69e: pack6 (cfg4: pouches 5/6 across pairs, x-0.026) L1 29/30 stable; seal_05 breaks (export mated gaps 3.3/4.1 mm). DECISION
  written (a re-export seal_05 / b L2 / c leave). raw_81aae: reported not fixable with the flat-bag tool.
- 2026-11-14T21:22Z session 4 end: all brief items done; WAITING header written; qd stopped (work/qd.stop); no PIDs running. DONE created.
  Inbox handled: 19:15 (staging), 19:16 (packed-bag, R150 wait), 19:18 (R150 approved -> done), 19:22 (pool/self-staging), 20:39 (pool default noted).

## Session 5 (23:12Z) inbox 23:12 (restage 019feb95 t0275: gate says NAS scene.usda md5 != VERIFY.scene_usda)
- t0275 staged dir is fixer1n's (11-13 22:46, scene_usda_md5 6b9b2ce7 = film re-export of that time). film_reexport/out isaac re-written
  11-13 23:49 and to_gcp isaac 11-14 04:22: both md5 ad4beee6 -> current released = ad4beee6 (assumed; ask coordinator to confirm).
- t0275: staged DIFF applies exactly to current base twin task.json (a758f059 -> 2facafab). runs/<t0275>/{isaac (to_gcp, ad4beee6), twin, twin_fix,
  staged_prev, goal_used.json}; L1 rel1 (toolkit level1 a4b32b18 / doab_eval 6cb7a08e) PID in rel1.pid.
- My 11 staged dirs vs current to_gcp scene.usda: work/restage_check.txt. Only 019ff662 stale (base 877b5554 -> released 0cf20f0e =
  crease re-export pipe 73c4e201, 11-14 11:13, to_gcp 19:27). Re-exporting twin_fix with LATEST film toolkit filmtk_8c9736be
  (tk_film8c, pipe usd_export e6f40d99) RSS_SOFT_UNCAP=near -> runs/<019ff662>/isaac_fix8c (exp8c.pid; scripts/exp_r.sh FRR=tk).
- t0275 is in film wait_selfcoll/wait_crease (held for its paired goal) -> selfcoll re-export may follow release.
- 23:18Z t0275 STAGED fixes_staged/<t0275>__tri2 (rel1 PASS 4/4 stable on ad4beee6; task.json only). REQUEST RELEASE pending (write with 019ff662).
- 019ff662 isaac_fix8c export ok (crease attrs 12, screws_light_stiffened 3, isaac_check ok strict); L1 fix8c running (fix8c.pid). Then restage __tri2 dir with --isaac isaac_fix8c.
- 23:2xZ 019ff662 restaged (fix8c 13/13 on isaac_fix8c c6dc8ab7, base isaac = released 0cf20f0e; old base in isaac_877b; fx assets now shipped).
  REQUEST RELEASE (t0275__tri2, 019ff662__tri2) written. No PIDs running. DONE recreated. Inbox 21:44 (pool bash runners: none queued by me), 23:12 handled.

## Session 6 (03:47Z) inbox to handle: 23:20 pinning, 23:32/02:00 pass2 (82, gs scratch/triage/pass2_scenes.csv), 23:36 DIFF paths, 00:02 bands, 00:34 publish_fix, 02:03 019ff200 t0125 INFRA, 03:05 d69e seal_05 re-export
- 03:55Z DIFF paths fixed in all 12 staged dirs (gs re-uploaded, stage.py patched), REQUEST RELEASE written. inbox 23:36 done.
- 03:58Z running: 019ff200 t0125 base0 (prev goal, L1TO 3600, PMT 2400; pid runs/<sid>/base0.pid); d69e s5_l1 (pack6 goal on seal_05 re-export isaac_s5 92d1060b) + pack8s5 (pack tool cfg4 on isaac_s5).
- pass2 work dir work/p2: cand.tsv (46 non-owned), l1/ (latest from_gcp L1 results), summ.txt (failing checks).
- 04:0xZ pass2 triage: ~35 of 82 already have ACCEPTED fixes_staged dirs (work/p2/fsm2.txt, VERIFY md5s in work/p2/fsv, to_gcp md5 work/p2/cur_md5.txt).
  Unstaged worked by me: work/p2/unstaged.txt. Pool jobs: scripts/pooljob.sh (bash runner, live toolkit, Result: self) -> work/pool_jobs.txt; scripts/poolget.sh fetches.
  Fixes so far (task-only, twin_fix/ops.json): GX011587 (washer history->L2, fix1 LOCAL), EM1-0728 (height reference arg removed, pool fix1),
  019fe5b7 (stem_seat regions inline in keyboard body frame, pool fix1), 019fd5b1 (b=white_string_edge_body_0, pool fix1/fix1hi).
- 04:10Z OUT pass2 triage written. staged: EM1-0728__tri2, GX011587__tri2 (not yet in a REQUEST RELEASE).
- 04:22Z REQUEST RELEASE batch1 (EM1-0728, GX011587) written. d69e fix_s05l2 local (seal_05 -> L2, pack6 goal, isaac_fr). pack8s5 gate FAIL / s5_l1 17/30 on 92d1060b.
- 04:2xZ STAGED 019fd5b1__tri2 (fix2 2/2). 019ffdd5: a_feature fix ok, active flap 8.55mm (t15 no effect; r2a=right carton fold shape pooled).
- 04:3xZ STAGED d69e0064__tri2 (fix_s05l2 29/29 on isaac_fr 6383 shipped as staged_isaac; seal_05->L2).
- STAGED 019ffb05__tri2 restage (rel1 1/1 on 2302).
- STAGED 019ffdd5__tri2 (fix1_r2aL 16/16). 45889e3c: zero-check L1 = pass False.
- STAGED 019fe5b7__tri2 (fix1L 12/12).
- 019ff200 t0125: pose-map build (twin_info.py: RSS build + sim.run(100) settle; model 2473 joint coords, MuJoCo FD solver on CPU, iteration overflow) >40 min -> base0 hits PMT 2400 at ~04:31 and continues degraded. Standalone build no limit (alarm 4h) PID in runs/<sid>/tinfo/pid -> tinfo/twin_info.json; then copy to twin/ as cache and re-run L1.
- 04:48Z 019ff200 base0: as predicted, pose map over 2400 s -> 3/3 stable but NOT VERIFIED (degraded). Standalone twin_info PID 678823 -> tinfo/twin_info.json; when done: cp to twin/twin_info.json (cache) and re-run L1 (base1).
- Pass-2 STAGED (7): EM1-0728, GX011587, 019fd5b1, d69e0064, 019ffb05 (restage), 019ffdd5, 019fe5b7; REQUEST RELEASE batches 1-3 written.
- Open: decisions 45889e3c / ea83fcee / fc14daef; de811901 bundle question; stale dirs of others reported. Stale pool jobs ca3945/fix1hi_cf062f (superseded) - ignore results.
- 04:5xZ inbox 04:46 handled: goal_md5/goal_npy_md5 added to 7 pass-2 VERIFYs (scripts/addgmd5.py); OUT written.

## Session 7 (05:17Z) inbox 05:02 (split: my half pass2_tri2.csv 41, all already classified; tri3 gets the rest)
- OUT 05:25Z split written. Only live item: 019ff200 t0125 standalone twin_info PID 678823 (started 04:30). Deadline ~06:30 then report evaluator option.
- 05:27Z bg wait bmp68ow8s (twin_info.json or PID exit or 06:30Z). Then: cp tinfo/twin_info.json twin/ and run L1 base1 (prev goal), or report evaluator option.
- 05:3xZ twin_info done (52 min). Cached into twin/twin_info.json (md5 5a9602ad; old degraded copy twin_info.degraded_0431.json). L1 base1 (goal_prev) PID 1009989.
- 05:26Z 019ff200 base1 PASS 3/3 stable non-degraded; uploaded to scratch/tri2/<sid>; OUT + REQUEST written. Session 7 items done.
- 05:27Z WAITING header written; no PIDs; DONE created. Inbox 05:02 handled.

## Session 8 (2026-11-15T05:33Z) inbox 05:32 (DIFF unified format): all 19 __tri2 DIFF.patch compliant (work/diffchk), dry-run apply OK. OUT written. No PIDs. DONE recreated.

## Session 9 (05:35Z) inbox 05:34: 45889e3c + ea83fcee = after-release (user), skipped, no staged dirs; OUT written. No PIDs. DONE recreated.

## Session 10 (2026-11-15T12:00Z) inbox 12:00 (film kit v3 publish_fix.sh 74a5553d: re-run for anything held for missing fields)
- DONE removed. Kit copy scripts/publish_fix_v3.sh (README work/kit3/README.md). Inputs: scripts/kitprep.sh <stagedir> -> work/kit3/in/<dir>/goal/ (from fixes_staged),
  twin = runs/<sid>/twin_fix. Staged VERIFY/DIFF + out VERIFY copies in work/kit3/v/<dir>/.
- VERIFYs lacking level1 goal_md5 (pre-04:46 rule): EM1-0310 04e8 GX011103 GX011137 GX011212 GX011477 GX015699 R150 019fda41 019fea70 t0275 019ff662.
  Twin(scene.py)-changing: R150 (never published), 019ff662 (out = custom twin, pre-kit), 019fda41 (kit v2 67b29ec7 publish).
- KIT_CHECK_ONLY on all 19 -> work/kit3/check1.txt
- 12:2xZ check2 (twin copies work/kit3/tw/<sid> = runs/<sid>/twin_fix dereferenced, no twin_info*): 14 film dirs CHECK_OK
  (019fda41/019ff662 needed full staged_twin: uploaded missing unchanged files incl. task.json to their staged_twin/).
  5 non-film (no film src; kit refuses): EM1-0310 GX011477 GX011587 R150 019fea70 -> addgmd5.py done for EM1-0310 GX011477 R150 019fea70 (GX011587 had it).
- 14 kit pool jobs posted prio 2 (scripts/kitjob.sh + run_kit_tri2.sh; list work/kit3/jobs.txt; out gs jobpool/out/tri2/kit3_*/RESULT.md).
  Paired-hold (wait_live) d69e t0275 019ffb05 04e8 posted with PUBLISH_PAIRED_OK = 'tri2 = fixer of the paired goal'.
- Next: poll results (gsutil cat out/tri2/<J>/RESULT.md), handle failures, then OUT summary + REQUEST RELEASE (kit-completed dirs).
- 13:40Z inbox 13:25 claims: 7 written (others held by tri1/tri3). 13 kit jobs PASS -> REQUEST RELEASE (18 dirs) written. Waiting kit3_21487b (d69e, claimed 12:18).
- bg wait b0wqjcw6g for kit3_21487b RESULT (until ~14:55Z)
- 14:55Z kit3_21487b runs ON THIS VM (pool_runner PID 3213102); queued in slot wait 12:18-14:37, export ok 14:43, bag tests 14:52. Runner timeout ~16:18Z. bg wait again.

## Session 11 (15:00Z) inbox 14:43 (ef6fe8df bag_bin floor geometry fix). kit3_21487b still running (pool_runner PID 3213102).
- ef6fe8df: base = released to_gcp (isaac 64d4c26d, twin scene.py 0218768d) in runs/<sid>/rel. twin_fix: bag_bin tray x .055->.095 (+40 mm) and spare_bag .05->.09
  (bin floor/end wall now clear of bag flap/strip/liner at x<=-0.0245; goal has no spare_bag/bin poses). Dev export with LATEST film kit 08f12c7a
  (tk_film08) -> runs/<sid>/isaac_fix (exp.pid). Next: verify z of strip/liner/flap vs floor in USD, L1 on prev goal (goal_used.json), then stage __tri2 + kit v3 publish.
- 15:2xZ ef6fe8df FINDINGS: twin_fix (bin +40 mm) export with kit 08f12c7a: RSS settle diverges (strip escapes 2.85 m, bag reset to built,
  liner 'peeled' at export). Probes (scripts/probe_ef6f.py, runs/<sid>/probe_*.txt, diag_* twins): no sticks -> strip still; either stick
  (flap_carrier_bond or liner_adhesion) alone flips the 2 g strip 180 deg about y in 2-4 steps; hold 0.1/5 only delays it (blow-up t~55);
  strip-on-lip layering (twin_fix2) worse; mass x5 still flips. Released twin is stable only because the static floor encloses the strip.
  => RSS stick-on-light-free-rigid coupling problem (robosimstudio scene/mechanisms stick). Isaac side fine: L1 fix1 PASS 9/9 stable (on the reset export).
  isaac_fix_s0 = --settle 0 export (scripts/exp_rs.sh SETTLE=0): clean, all mechanisms stuck at export. L1 fix1s0 running (pid file). twin_info pose map
  also settles in RSS -> name_map issue backing_card in fix1 start. Next: DECISION in OUT (a RSS stick fix / b settle-0 export / c leave + L2 note).
- 15:20Z ef6fe8df STAGED fixes_staged/<sid>__tri2 (fix1s0, isaac_fix_s0 32b1bf47). OUT: REQUEST film override FR_SETTLE=0 written. Next: when kit
  has the override, publish via kit v3 (scripts/kitprep.sh + publish_fix_v3.sh / KIT_POOL=1), REQUEST RELEASE, tell coordinator to NOTE l2a.
- 15:25Z kit3_21487b (d69e) FAILED: runner timeout + kit L1 25/29 on fresh export (pack goal tied to 6383). Orphan export PIDs 49084/49089 killed.
  DECISION written (a release task-only on 6383 / b rebuild pack goal on fresh export + KIT_START / c hold). No PIDs running.
- 15:27Z WAITING header written; session end. No PIDs. DONE not created (ef6fe8df publish + d69e pending).

## Session 12 (2026-11-15T15:23Z) inbox 15:07 (GX011212 goal_npy_md5) + 15:13 (kit v4 POOL MODE)
- GX011212__tri2 VERIFY: level1.goal_npy_md5 added (from run record goal_files_md5.json); REQUEST RELEASE written. Inbox 15:07 handled.
- ef6fe8df: kit v4 (publish_fix c12678de, copy work/kit4/) KIT_CHECK_ONLY CHECK_OK with base = DIR NAME (egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d__tri2, not gs path); inputs work/kit3/{tw,in}/.
  Kit LATEST 08f12c7a has no ef6fe8df FR_SETTLE=0 override yet -> waiting. Then KIT_POOL=1 publish (inbox 15:13 noted), REQUEST RELEASE, tell coordinator NOTE l2a.
- d69e0064: still waiting on the decision (15:25Z). No PIDs running. DONE not created.

## Session 13 (2026-11-15T15:26Z) inbox 15:25 handled: d69e already released (option a) -> kit claim claims_kit/<d69e> (mine) removed. ef6fe8df parked for f7c
  (FR_SETTLE=0 refused). Only open item: ef6fe8df after f7c answers (then KIT_POOL=1 publish, REQUEST RELEASE, NOTE l2a). WAITING written. No PIDs. DONE not created.

## Session 14 (2026-11-15T15:26Z) inbox 15:26 (kit v5, KIT_POOL=1 for all publishes) noted -> use for ef6fe8df when f7c answers. Nothing else open; WAITING already written (15:26Z). No PIDs. DONE not created.

## Session 15 (2026-11-15T15:41Z) no new inbox items (last 15:26). Still WAITING on f7c for ef6fe8df (header 15:26Z already written). No PIDs. DONE not created.

## Session 16 (2026-11-15T15:44Z) inbox 15:43 handled: ef6fe8df stays parked until coordinator says f7c option A is deployed (then KIT_POOL=1 v5 publish, REQUEST RELEASE, NOTE l2a).
  No other queue items (pass-2 half fully classified/staged). WAITING header (15:26Z) still current, not repeated. No PIDs. DONE not created.

## Session 17 (2026-11-15T15:59Z) no new inbox items (last 15:43, handled). Still parked: ef6fe8df until the f7c option A deploy. WAITING (15:26Z) still current. No PIDs. DONE not created.

## Session 18 (2026-11-15T16:14Z) no new inbox items (last 15:43). Still parked: ef6fe8df until f7c option A deploy. WAITING (15:26Z) still current. No PIDs. DONE not created.

## Session 19 (2026-11-15T16:29Z) no new inbox items (last 15:43). Still parked: ef6fe8df until f7c option A deploy. WAITING (15:26Z) still current. No PIDs. DONE not created.

## Session 20 (2026-11-15T16:44Z) no new inbox items (last 15:43). Still parked: ef6fe8df until f7c option A deploy. WAITING (15:26Z) still current. No PIDs. DONE not created.

## Session 21 (2026-11-15T16:59Z) no new inbox items (last 15:43). Still parked: ef6fe8df until f7c option A deploy. WAITING (15:26Z) still current. No PIDs. DONE not created.

## Session 22 (2026-11-15T17:15Z) no new inbox items (last 15:43). Still parked: ef6fe8df until f7c option A deploy. WAITING (15:26Z) still current. No PIDs. DONE not created.

## Session 23 (2026-11-15T17:3xZ) inbox 17:26 handled: kit v6 LIVE (LATEST filmtk_6355aa7e, pipe 05fb206e, publish_fix.sh 709f94ff; KIT_START writes start poses to manifest) -> use v6 + KIT_POOL=1 for the ef6fe8df publish.
  ef6fe8df still parked: f7c option A deploy not yet announced. WAITING (15:26Z) still current. No PIDs. DONE not created.

## Session 24 (2026-11-15T17:27Z) inbox 17:26 (kit v6) + 17:27 (odd-parity scenes from scratch/tri3/open_list.tsv; self-check pending stagings vs kit v6)
- 17:30Z kit v6 KIT_CHECK_ONLY ef6fe8df CHECK_OK (work/kit6/check_ef6f.txt). OUT written. Polling for scratch/tri3/open_list.tsv.
- 17:55Z open_list.tsv (6): odd = 898c69ae/GX011574 (f7e), raw_7543 (crease, classified, L2 rec). 019fea70 even, mine, awaiting release. OUT + WAITING written. Inbox 17:26/17:27 handled. No PIDs. DONE not created (ef6fe8df).

## Session 25 (2026-11-15T17:50Z) no new inbox items (last 17:27, handled). open_list.tsv unchanged (17:49Z). Still parked: ef6fe8df until f7c option A deploy. WAITING (17:55Z) still current. No PIDs. DONE not created.

## Session 26 (2026-11-15T17:56Z) inbox 17:56 (kit v7 publish_fix.sh 58feefcb; claim ownership check, per-run gate evidence) noted -> use v7 + KIT_POOL=1 for the ef6fe8df publish.
  open_list.tsv unchanged (17:49Z). Still parked: ef6fe8df until f7c option A deploy. WAITING (17:55Z) still current. No PIDs. DONE not created.

## Session 27 (2026-11-15T17:57Z) inbox 17:57 = duplicate of 17:56 (kit v7, noted). open_list.tsv unchanged (17:49Z). Still parked: ef6fe8df until f7c option A deploy. WAITING (17:55Z) still current. No PIDs. DONE not created.

## Session 28 (2026-11-15T17:59Z) inbox 17:56/17:57 (kit v7 noted) + 17:57 stack-collapse review (04e8f42b, GX011116, 019ff122): done, all three settling/not collapsed,
  NOTE in OUT; tool scripts/stk_pairs.py, data work/stk/. Still parked: ef6fe8df until f7c option A deploy. No PIDs. DONE not created.

## Session 29 (2026-11-15T18:11Z) inbox 18:10 (notvalid58.tsv: my 24 rows assign=tri2) -> work/nv58/{nv.tsv,mine.txt,claims.txt,frclaims.txt,fs.txt}
- skip (live triage claim tri1/tri3): 535f7809 7ef6ee90 8686c06e c03acad4 de811901 019ff5d7 162251 830e9248
- skip (live film/fg1/f7c, tri1): 61ffc4dc 77a9ce61 8c34603b (fg1 staged today), 91ab9c25 (f7c), 85eb8669 GX011128 (tri1), GX011574 (f7e), raw_7543 (crease)
- candidates: e77b8baf (fixer2p staged 11-14), GX011112 (staged 11-12), c06c7816 (staged 11-14), fcf71dbd (goal_invalid), 019fe12e (staged 11-13, crease pool),
  R150 (mine staged), raw_81aae (mine, reported), 84d6a129 (exporter soft-attach gap -> REQUEST to coordinator)
- 18:3xZ REQUEST re-score with staged goal written (R150 PASS, e77b PASS); pending pool f3c5d3 (019fe12e) bd1ec9 (c06c); local pack1 fcf71dbd PID 680292. GX011112: snaps break for real (joint_breaks) -> REQUEST scene_defect.
- 18:5xZ scan58 (37/58 staged goal != last L1 goal) NOTE written; c06c rel1 PASS. fcf71dbd: pack1/2/3 gate FAIL (film in box: 1 bag/3 bags/2 bags); probe3 (scripts/probe_filmin.py) PID 783304 to locate the points. 84d6/GX011112 REQUEST written.
- 19:1xZ fcf71dbd probe4: counted film pts = film penetrating the 2 mm lid near hinge edge (box off-centre in bag, 11 mm to seam) -> check OK; pack5 (grid 1x1 centred) pack6 (+clear 4mm) PIDs in runs/<sid>/pack{5,6}.pid
- 19:2xZ fcf71dbd pack5/6 FAIL too -> REQUEST (physics film/thin lid) written, evidence on gs scratch/tri2/<sid>/. No local PIDs.
- 18:4xZ inbox 18:15/18:31/18:32 handled: rescore_staged.tsv posted (019fe12e pending pool f3c5d3), NOTE handover. Now v2 rows (work/nv58/nv2.tsv, assign tri2).
- 18:5xZ v2 rows (10): skip live 7ef6 (tri1 13:29), b9f27076 + 6dd5c6df (fg1), GX011128 (volbind/tri1), c03acad4 (tri3); classify GX011574 (MPM exporter parked),
  Video_8e0ce819 (after-release user), raw_81aae (needs standing-bag drape; upright check). Actionable: 019fea70 (my staged task-only fix NOT released;
  pool rel2 tri2_rel2_a926dc), 0ead91b2 (released = staged ff4811ec, mis-scored goal; pool tri2_rel1_061df8). Pending pool: f3c5d3 (019fe12e).
- 19:0xZ inbox 18:44/18:56 handled (GX011112 dropped -> tri4; fcf71 -> f7c2; 84d6 film). 019fea70 rel2 PASS -> REQUEST RELEASE written. Waiting pool f3c5d3 (019fe12e) + 061df8 (0ead91b2) -> rescore_staged.tsv.
- 19:1xZ rescore_staged.tsv complete (5 PASS), OUT written. Remaining mine: 019fea70 awaiting release; rest classified/skipped.
- 19:2xZ inbox 18:59 (re-score service fixed, rescore_queued.tsv) + 19:05 (019fea70 publish via kit v7) handled: kit refuses (no film src) -> REQUEST (a) src upload / (b) task-only release.
  Kit v7 copy work/kit7/. Open: 019fea70 (waiting coordinator), ef6fe8df (waiting f7c option A). No PIDs.
- 19:17Z WAITING written; session 29 end. No PIDs. DONE not created (019fea70, ef6fe8df).

## Session 30 (2026-11-15T19:17Z) no new inbox items (last 19:05, handled). Still waiting: 019fea70 (src upload / task-only release), ef6fe8df (f7c option A), ops re-scores. WAITING (19:17Z) current. No PIDs. DONE not created.

## Session 31 (2026-11-15T19:27Z) inbox 19:26 handled: 019fea70 t0156 -> option (b) task-only release, coordinator routes it to the release agent (nothing for me).
  ef6fe8df: f7c A1c gate verdict pending; coordinator will announce deploy -> then kit v7 KIT_POOL=1 publish, REQUEST RELEASE, NOTE l2a.
  Re-score results of my v2 rows come from the ops queue (rescore_queued.tsv); act only if one fails with the released goal. WAITING (19:17Z) still current. No PIDs. DONE not created.

## Session 32 (2026-11-15T19:37Z) inbox 19:37 handled: 019fea70 t0156 RELEASED -> closed. Open: ef6fe8df (f7c option A deploy), act on ops re-scores only if one fails
  with the released goal (no results file yet on gs scratch/tri3). WAITING 19:38Z written. No PIDs. DONE not created (ef6fe8df).

## Session 33 (2026-11-15T19:44Z) inbox 19:44: A1c CENSUS (fed pins on light <10 g rigid bodies with soft hold k<500) -> gs scratch/tri2/a1c_census.tsv + NOTE. Work dir work/a1c.
- 20:1xZ census: specs of all 900 to_gcp twins (scripts/a1c_specs.py -> work/a1c/best.json); fed pins probe scripts/a1c_probe.py (RSS build, 26 s ef6f). ef6f: liner_adhesion k=50 x45 nodes, flap_carrier_bond k=1 x30 on 2 g strip; card_lamination k=0.1 x117 on 4 g card.
- 20:2xZ probe_all (99 twins: stick/soft-kind mechs + f7c list) PID 2389798 -> work/a1c/probe/<sid>.txt; done flag probe_all.done

## Session 34 (2026-11-15T21:15Z) continuing A1c census
- probe_summary.json (scripts/a1c_summ.py in work/a1c): 85/97 ok; 'no mechanisms' fails = 0 fed pins. Running: redo.txt chain (019fe12e probe), queued redo2 (2cfa0172, 84d6a129 re-fetched twins, shell waits for probe_all.done),
  redo3 (d2d03f0f TagCord->0.1 g join, 019fe477 chain; found by best.json particle-kind scan) PID in work/a1c/probe3.pid.
- LIGHT+SOFT so far: ef6fe8df (adhesive_strip 2 g: liner_adhesion k=50 x45, flap_carrier_bond k=1 x30; backing_card 4 g card_lamination k=0.1 x117), 4e47fa94 card_tab_bond 5 g k=1 x48,
  705bcec1 card_lamination_2 6 g k=0.1 x136, 7680a640 tag_strip_snap_1/2 3 g k=74 x27, raw_a8fdc5ab flex_terminal_bond 0.5 g k=400 x5.
- 22:2xZ census DONE: gs scratch/tri2/a1c_census.tsv + NOTE in OUT. No PIDs. Open: ef6fe8df (f7c option A deploy).
- 2026-11-15T22:17Z WAITING written; session 34 end. DONE not created (ef6fe8df).

## Session 35 (2026-11-15T22:18Z) inbox 22:14 (after-release list) handled: GX011587__tri2 ACCEPTED -> ACCEPTED.withdrawn + STATUS.md 'do not release'; NOTE in OUT.
  Others on that list were never staged by me. Open: ef6fe8df (f7c option A deploy). No PIDs. DONE not created.

## Session 36 (2026-11-15T22:27:02Z) inbox 22:26 (free: work-stealing on unstarted notvalid58_v2 rows, claim first)
- 2026-11-15T22:27:59Z scan: no unstarted unclaimed rows (details OUT). WAITING written. No PIDs. DONE not created (ef6fe8df). Inbox 22:26 handled.

## Session 37 (2026-11-15T22:43:16Z) no new inbox items (last 22:26, handled). No re-score results on gs yet (only rescore_queued.tsv 18:59Z). Open: ef6fe8df (f7c light/soft A1c fix). WAITING (22:27:59Z) still current. No PIDs. DONE not created.

## Session 38 (2026-11-15T22:58Z) no new inbox items (last 22:26, handled). No re-score results on gs yet. Open: ef6fe8df (f7c light/soft A1c fix). WAITING (22:27:59Z) still current. No PIDs. DONE not created.

## Session 39 (2026-11-15T23:13Z) no new inbox items (last 22:26). No re-score results on gs yet. Open: ef6fe8df (f7c light/soft A1c fix). WAITING (22:27:59Z) still current. No PIDs. DONE not created.

## Session 40 (2026-11-15T23:28Z) no new inbox items (last 22:26). No re-score results on gs yet (only rescore_queued.tsv). Open: ef6fe8df (f7c light/soft A1c fix). WAITING (22:27:59Z) still current. No PIDs. DONE not created.

## Session 41 (2026-11-15T23:44Z) no new inbox items (last 22:26). No re-score results on gs yet. Open: ef6fe8df (f7c light/soft A1c fix). WAITING (22:27:59Z) still current. No PIDs. DONE not created.

## Session 42 (2026-11-15T23:45Z) inbox 23:44 (f7c2: ef6fe8df strip flip = TWIN's flap_carrier_bond preload; fix the twin, republish kit v7)
- Confirmed: twin_fix lip (top layer past mouth, built flat at z .772) is 4.8 mm over strip top; stick anchors far nodes at R=2 mm -> 30 nodes
  preloaded (max stretch 5.7 mm incl. edge row). Ref frames: ordinary self-seal OPP bag, no pre-tensioned flap.
- twin_fix3 (runs/<sid>/twin_fix3, from twin_fix incl. bin +40 mm): bag lip_angle -.14989 (last lip row droops 2.8 mm -> exactly R on strip),
  strip + liner x +3.5 mm (-.032 -> -.0285; that row lands on bare strip beside the liner; liner/strip relation unchanged),
  flap_carrier_bond reach .006 -> .001. scripts/flapgap_ef6f.py: 13 bonded nodes all at 2.0 mm (stretch 0), bag-liner clear 5.7 mm.
- Local live RSS (old solver) still flips the strip (probe_twin_fix3.txt) - as before with either stick alone. Testing on f7c 16:20 A1c
  prototype stage (work/a1cfb/stage, feedback a78df376 / bridge 8ce52e3e): logs work/a1cfb/a1c16_{twin_fix,twin_fix3}.log.
  f7c2's corrected engine is NOT on gs (stageS_pkg is shell sampling, different fix).
- 00:0xZ a1c16 settle: twin_fix3 strip still (q identity), twin_fix also still on that prototype. RESTAGED fixes_staged/<sid>__tri2 with twin_fix3
  (scene.py 299f5b48, DIFF from work/restage_ef6f3; old VERIFY/staged_isaac/results/ACCEPTED/DIFF/FIX -> superseded_fix1s0/; no VERIFY now).
  Kit v7 KIT_CHECK_ONLY CHECK_OK (work/kit7/check_ef6f_fix3.txt; twin input work/kit7/tw/<sid>, goal work/kit3/in/<sid>__tri2/goal/goal_used.json b791165b).
  Uploaded gs scratch/tri2/<sid>/twin_fix3/. OUT + WAITING 00:03Z written. Inbox 23:44 handled.
- NEXT when the f7c engine is deployed: KIT_POOL=1 bash work/kit7/publish_fix.sh <sid> work/kit7/tw/<sid> work/kit3/in/<sid>__tri2/goal/goal_used.json <sid>__tri2
  (refresh kit copy if LATEST changed), then REQUEST RELEASE + tell coordinator to NOTE l2a. No PIDs. DONE not created.

## Session 43 (2026-11-16T00:11Z) no new inbox items (last 23:44, handled). Still parked: ef6fe8df kit v7 publish waits on f7c engine deploy. WAITING (00:03Z) still current. No PIDs. DONE not created.

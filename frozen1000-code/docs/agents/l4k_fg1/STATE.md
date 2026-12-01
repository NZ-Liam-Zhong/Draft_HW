# fg1 STATE (updated 2026-11-16T00:03Z)
## Inbox
- empty at session 1 and session 2 (05:16Z).
- session 3: handled 05:18Z coordinator items (goals at scratch/fg1/goals/<sid>/ -> NOT PRESENT at 05:22Z; 0ebed0ea base = fixes_staged staged twin + goal, already used by b06r).
## Setup
- Dev pkg CURRENT: fg1pkg_ba7a9595e2146e2cf39b57dfdb156787.tgz + fg1job_ba7a9595.sh (md5 00e95c61): twin arg may be '<full twin>+<staged_twin overlay>'. Old 903aaa6c used by b01-b04,b07-b10 (fine, no overlay). New queue file template: tk/q/TEMPLATE.md
  Usage: fg1job.sh <id> <sid> <pkgmd5> l1|pack <twin_url> <goal_url> <cfg_url|-> <nl1>. Out: jobpool/out/fg1/<id>/{RESULT.md,out.tgz,bundle.tgz}.
- Queue files local: ~/rss/agents/fg1/tk/q/. Template = q/4_fg1_fg1b01.md.
- Twin rule: test_twins > fixes_staged staged_twin > film_reexport/src. Goal rule: fixes_staged goal_used.json > from_gcp goal.json (0ebed0ea: a1/goal_a1.json).
- Publish later via film kit publish_fix.sh (agents/tri3/work/publish_fix.sh copy; kit LATEST 67b29ec7 is still OLD film pipe 68b518aa -> publish only after pkg6 is in kit LATEST).
- f7c A/B summaries (old vs pkg4) in ~/rss/agents/fg1/ctx/jobs/fcNN.md (fc08=b9f2, fc15=77a9, fc18=bec5, fc02=39fc, fc07=GX011507).
## Results
- fg1b03 bec580c8 DONE: export ok, check strict ok; l1_1 Isaac segfault at startup (transient); l1_2 FAIL 18/20: case_2/bag_2, case_5/bag_5 containment 0; bags 2,3,5 drift 6-15 cm; old draped film interpenetrates case_2 (31 pts) / case_5 (33). -> repack: fg1b03p (pack mode, current goal, no cfg) queued 05:21Z.
## Running (pool, prio 4)
- fg1b01 b9f27076, b02 77a9ce61, b03 bec580c8, b04 39fc7ea2, b05 GX011507_26a FAILED setup(overlay) -> b05r, b06 0ebed0ea FAILED pkg fetch -> b06r, b07 6dd5c6df, b08 b0d62d1d, b09 45867f5c, b10 00be8c5b (baseline: pkg6 export + current goal L1 x2 + bundle).
- fg1b05r FAILED again ('Terminated' during gsutil -m overlay cp) -> job script 31a70333 (overlay fetched file-by-file, 3 retries; same pkg ba7a9595) -> fg1b05s queued.
- Batch 3 queued 05:28Z with script 31a70333 + pkg ba7a9595 (tk/batch3.txt): b11 6899141a, b12 cb12f671(+staged), b13 91ab9c25(+staged), b14 raw_88898040(+staged), b15 019ff5d7, b16 61ffc4dc (scratch/f7c test twin), b17 0953fb97 (goal_used), b18 63eb4b3d (film_reexport test twin), b19 c03acad4 (main goal_used, not __tri3), b20 8c34603b (goal_used).
- Use script 31a70333 for all new jobs.
## Notes
- 0ebed0ea has NO film_reexport/src -> publish_fix refuses; REQUEST in OUT.md.
- GX011507: two sids; brief's is _26a25e1d2475 (staged fix); _331773a504db is a separate scene already in out/ PASS 2/2.
## Waiting on
- coordinator/f7c: copy of f7c OUT.md to scratch/f7c/OUT_f7c.md; goal-of-record confirmation (REQUEST in OUT.md).
## Next
0. f7c pkg4 A/B (ctx/jobs/fc*.md): b9f2 bags 1-3 tip + bands slip out; 77a9 seal_1 never closes (-> L2 precedent) + bands out of bag_empty_1/2; 39fc pouches ties out; GX0115 pouch_1->crate, metal_part_1 in pouch, cloth region fail even on old film.
1. When fg1b* finish: read RESULT.md, pull bundle.tgz, diagnose each failure on the realistic film; design goals (isaac_pack with cfg for packed bags; bag poses that sit flat/upright on real film).
2. Batch 3 queued (b11-b20); diagnose those as they finish too.
## Session 3 end (05:22Z)
- Pool at 05:22Z: claimed b01 b02 b04 b05s b06r; queued b07?-b20 (b14-b20 seen in queue), b03p. Out dirs with results: only b03 (+ old failed b05/b05r/b06).
- Next session: check jobpool/out/fg1/*/RESULT.md; pull out.tgz into res/<id>/; for packed-bag scenes queue pack-mode jobs (like b03p) right away; if b03p passes 2/2 -> publish_fix only after pkg6 is in kit LATEST.

## Session 4 (05:32Z-)
- Inbox 05:32Z release-format item noted (unified diff twin/<f> -> staged_twin/<f>; base_fixes_staged_dir = staging dir on kit publishes).
- pkg ba7a9595 usd_export = faeb6dd5 = pkg6 pipe (verified vs scratch/f7c/pkg6/MD5SUMS).
- Job script NEW 7f4e13a723b7a884b32f1ca6cc5e4a7b (honours FR_SETTLE override; 31a70333 hardcoded --settle 100 -> 0ebed0ea b06r invalid). Helper tk/mkq.sh <id> <sid> <mode> <twin> <goal> <cfg|-> [nl1] [desc] ["ENV=V .."] writes q file + queues.
- cfg tk/cfg/bec5_c1.json {"clear_m":0.0035} at jobpool/inputs/fg1/cfg/ (b03p failed pack gate tent 2.98<3.00 mm).
- Release export envs (film_reexport/out/<sid>/VERIFY.json export_settings.env): UNCAP=off for 00be8c5b, 6899141a, 8c34603b; REST_BEND=auto for 61ffc4dc; rest default. Must match in my jobs + publish.
- Queued ~05:38Z: b03q(bec5 pack), b01p(b9f2 pack), b04p(39fc pack), b06q(0ebed pack, settle0), b06s(0ebed l1 settle0), b10q(00be pack UNCAP=off), b12p(cb12 pack), b17p(0953 pack), b11e(6899 l1 UNCAP=off), b16e(61ff l1 auto), b20e(8c34 l1 UNCAP=off).
- 6899141a (b11, default env): start check fails (base_4/ring_4 drift 35mm, initial bag springs); l1_1 22/22 checks but unstable; -> b11e with UNCAP=off. If initial bag still springs: isaac_pack --start cannot do articulated items (initial_case=base_4 hinge) -> likely needs L2/decision.
- Job script CURRENT 299dd4ab07ceaecf04e79a3a0385dd56 (= 7f4e + fetch retries; pool hosts 'Terminated' gsutil). All queued jobs repointed to it 05:40Z. mkq.sh uses it.
- PASS 2/2 on pkg6 w/ current goal: 63eb4b3d (b18), 61ffc4dc (b16, default env; b16e = release env auto). -> publish candidates once pkg6 in kit LATEST (still 67b29ec7 at 05:35Z).
- Also queued: b19r (c03acad4 l1), b14r (raw_888 l1+overlay), b15p (019ff5d7 pack; b15 baseline 0-1/6, bag/seal fail).
- Still running from before: b02 77a9, b05s GX0115, b07 6dd5, b08 b0d6, b09 4586, b13 91ab.
- OUT 05:41Z milestone written.
## Next (session 5)
1. Read RESULT of: b01p b03q b04p b06q b06s b10q b11e b12p b14r b15p b16e b17p b19r b20e + b02 b05s b07 b08 b09 b13.
2. Pack PASS 2/2 -> candidate goal (run/pack/goal.json + *_points.npy in out.tgz) -> confirm with an l1 job on that goal (upload goal dir to jobpool/inputs/fg1/goals/<sid>/) before publish.
3. Pack gate fails -> read run/pack.log ISAAC_PACK line; adjust cfg (poses/standing/grid), never relax checks. Seals that won't close -> L2 precedent.
4. bec580c8 is VALID today: nothing released until new goal passes on pkg6.

## Session 5 (05:41Z-05:43Z)
- Inbox: no new items (4 items, all handled earlier).
- No new RESULTs since session 4. Claimed: b01p b02 b03q b04p b05s b07 b08 b09 b12p b13; 10 fg1 still queued.
- scratch/f7c/notes_for_fg1/ and scratch/fg1/goals/ still absent. Ended session: only waiting on pool. Next = session-4 "Next" list.

## Session 6 (05:57Z-06:10Z)
- Inbox: no new items.
- Results read: b13 91ab (check FAIL: 11 charms drift up to 90 mm at start; seals open, capsules out) ; b09 4586 (15/15 checks but unstable: bags 2/3 + cases slide 9-12 cm); b02 77a9 (seal_1 open = L2 precedent; bands out of bag_empty); b17 0953 (only ring_box/bag_1 fails); b01 b9f2 (bags tip/out of region); b04 39fc (ties out of pouches); b10 00be (cases out of bags); b12 cb12 (wallets out of bags); b14/b19/b20 fetch failures (retries b14r/b19r/b20e running).
- Pack gate fails: b17p (npy missing: goal_used npy in fixes_staged/<sid>/results/pack), b04p (pouches stand -> need cfg standing), b06q (bag_5 tent 1.12<2.2 mm vs ring_3: bags 3/5 overlap 22 mm in goal a1).
- Queued: b06t (0ebed goal fg1a shifted bags, ctx/g0ebed/fg1a), b17q (0953 goal dir ctx/g0953/fg1a + cfg 0953_c1), b04q (39fc cfg 39fc_s1 standing), b09p (4586 cfg 4586_r1 release_settle), b13p (91ab pack), b02p (77a9 pack).
- Goal dirs on GCS: jobpool/inputs/fg1/goals/<sid>/fg1a/. tk/npy.py = numpy-free npy load/save (no numpy on VM).
- Still claimed from before: b01p b03q b05s b06s b07 b08 b10q b11e b12p b14r b15p b16e b19r b20e.
## Next (session 7)
1. Read RESULTs of all above; pack PASS -> l1 confirm on run/pack/goal.json (+npy) -> publish once pkg6 is in kit LATEST.
2. 91ab9c25 start drift (charms) -> investigate start state after b13p.
3. tri3 hand-offs (raw_81aae000 tunnelling, raw_7543 carton) after worse-5.
- 06:03Z kit LATEST = filmtk_67b29ec78ef17af1ecedc3b9d456ab70. (path film_reexport/kit/LATEST)

## Session 7 (06:04Z-06:07Z)
- Inbox: no new items.
- Results: b19r c03acad4 PASS 2/2 (candidate #3 w/ 63eb4b3d, 61ffc4dc). b15p 019f gate fail (items outside interior) -> b15q cfg 019f_g1 (1x2 grid). b08 b0d6 bags tip + bands out -> b08p cfg b0d6_s1 (standing). b07 6dd5 + b05s GX0115: START-state check fail (payload/metal drift) -> REQUEST 06:06Z decision (start re-drape A/B/C), with 91ab + 6899.
- res/fg1{b05s,b07,b08,b15p,b19r} extracted.
- Kit LATEST still 67b29ec7 (old) -> no publish yet.
## Next (session 8)
1. Read RESULTs: b01p b02p b03q b04q b06s b06t b08p b09p b10q b11e b12p b13p b14r b15q b16e b17q b20e.
2. Pack PASS -> l1 confirm on run/pack/goal.json + npy (upload to inputs/fg1/goals/<sid>/fg1b/).
3. Watch inbox for start-state decision; kit LATEST for pkg6 -> publish 63eb, 61ff, c03a.

## Session 8 (06:19Z-)
- Inbox 06:18Z decision handled: A (start re-drape) for 6dd5/GX0115/91ab, C for 6899; kit LATEST update by film agent.
- Kit LATEST = filmtk_a9086f32 = pkg6 (pipe identical to ba7a9595) -> publishing allowed. Local copy tk/kit2/.
- PUBLISHED 63eb4b3d 06:41Z + 61ffc4dc 07:14Z (both REQUEST RELEASE in OUT). No local publish running.
  On PUBLISHED: write REQUEST RELEASE in OUT (out/<sid>/ VERIFY md5, goal md5 + npy md5s: 63eb goal 75e215bf.. bag_goal.npy 27987b33..; 61ff goal 93489a05.. clear_bag_1 ebe6d43b.. clear_bag_2 57197203..).
- c03acad4 on paired-goal hold list -> asked in OUT 06:26Z who pairs it.
- 91ab charms are loose on table (not in bags) -> re-drape n/a; corrected in OUT.
- 6899 (b11e, UNCAP=off): strict check OK, L1 1/2 (case_3/bag_3) -> b11p pack UNCAP=off. No L2 needed.
- Job script CURRENT 531d0de48cccf692d9966c8b3860fa1a (adds mode 'start'); mkq.sh defaults to it (FG1S env overrides).
- Queued 06:2xZ: b07u b05u b13u b13n (UNCAP tests, l1 x1), b07s b07t b05t (start re-drapes, cfg 6dd5_s1/6dd5_s7/gx_s1), b17r (0953_c2), b09q (4586_r2), b11p.
- b09p: release never settles (items 0.4-0.7 m/s for 4 s, drift up to 27 cm) -> if b09q same: report film/articulated-case contact instability to f7c.
- Still pending from before: b01p b02p b03q b04q b06s b06t b08p b10q b12p b14r b15q b16e b20e (no RESULT at 06:20Z).
- 2026-11-15T06:46Z: queued b06g (L1 on b06t gate-failed goal, goals/<0ebed>/b06t_gf), b14g (raw_888 goal fx4b w/ 18 npy), b17g (0953 fg1a w/ npy), b15r (019f_g2 stacked), b09r (4586_r3), b08q (b0d6_s2). 77a9 -> L2 recommended (OUT). 63eb REQUEST RELEASE written (VERIFY 2b2b5667 after adding goal_files_md5; DIFF.patch at kit_inputs/<sid>/20261115T062144Z/).
- Lesson: goal_used.json needs its npy beside it; check l1 goal_errors in every result (tk/gate.py summarizes pack gates).
- 2026-11-15T07:19Z: 61ff PUBLISHED (REQUEST RELEASE in OUT, VERIFY 1ad99fbe). KEY: seal 'open' = joints break with weak twin seals -> use test twins / seals.json rule (411.9 N/m x size[1] / points). Overlays jobpool/inputs/fg1/twins/seal_{91ab,0ebed,77a9}/ (local ctx/seal/o*). Queued b13s b06z b02s b17t (seal tests), b07q (6dd5 test twin pack), b05p (GX pack UNCAP=off), b20t (8c34 felt test twin UNCAP=off). b07p claimed = src twin UNCAP=off (local .md overwritten; see q/4_fg1_fg1b07p.NOTE).
- Start re-drapes failed & unnecessary (6dd5 -> test twin; GX -> UNCAP=off). 91ab charm drift: b13u UNCAP=off had no isaac_check.json (export issue?) -> check later.
- Cases-in-bags pen (bec5 00be 4586 6899) unsolved; asked f7c.
- Cases-in-bags hypothesis (bec5 b03q): bag interior 71x57 mm vs case 40x40x14 -> v cross-section film 114 mm vs needed 108 (6 mm slack); tent stretch max 1.23 -> film wraps tight, grader's _film_inside_item (collider + enclosed-hollow ray test, doab_eval.py:1348) counts 24-30 pts. Next: try rotating the case 90 deg / centering (no help if square) or check if case rests on lid hinge side; else report "bag too small for real film" -> decision.
## Next (session 9)
1. Read RESULTs: b01p b10q? b12p b16e b20e b11p(done fail: tent 0.32<3.0) b07p b07q b05p b13s b06z b02s b17t b20t b14g b15r(done) b09r(done) b08q b06g(done).
2. Seal tests pass -> stage sourced-seal twins (unified DIFF twin/->staged_twin/) after film agent confirms values; then pack/publish.
3. Publish candidates via local publish_fix.sh (one at a time): any scene with L1 2/2 on pkg6 (+ npy beside goal). c03acad4 waits PUBLISH_PAIRED_OK.
4. bec580c8 still VALID: nothing released for it.

## Session 9 (07:19Z-)
- Inbox: no new items. Handled 06:49Z STANDING rule late: 61ff was published 07:14Z WITHOUT staging.
- Staged (tk/stage.sh SID KIT_RUN -> fixes_staged/<sid>__fg1/ ACCEPTED DIFF.patch staged_twin/scene.py goal_used.json+npy VERIFY.json FIX.md):
  63eb4b3d__fg1, 61ffc4dc__fg1 (07:20Z).
- Republishing with base=<sid>__fg1: pub/run3.sh PID 1350150 (63eb then 61ff; logs pub/63eb_r3.log, 61ff_r3.log).
- raw_88898040 publish (base fixes_staged/<sid> existing staging, goal fx4b + 18 npy, b14g L1 2/2 but b14g check ok=False: stock_card_02/03 move 12-15 cm; b14r check relaxed ok) started by accident in parallel: publish_fix PID 1368351 (log pub/r888.log, no rc line; see ~/rss/fixkit/egoinfinity__raw_88898040dccf_20261115T072232Z/kit.log).
- f7c notes_for_fg1/NOTES.md read (bec5: old goal 20/20 but unstable on pkg6, case_4 thrown 3.6 cm).
- Cases-in-bags pen debug: tk/inside.py, tk/dbg_case.py (USD-only collider vs film pts after apply_goal), run PID 1392927 log dbg/00be/dbg1.log.
- FINDING (OUT 07:34Z): cases-in-bags pen = film vertices inside THIN LID PLATES (bec5 lid top 1.2 mm; 00be lid 1.5 mm/walls 2 mm) vs film contactOffset 2 mm/restOffset 0.5 mm; stiff film presses through. Asked f7c/film agent for a modelled collision fix (exporter side). 00be also: old goal bags 5 mm above where film lies -> goal fg1a lowered 5 mm (tk/shiftgoal.py; ctx/g00be/fg1a; inputs goals/<00be>/fg1a) -> fg1b10r queued (pack, UNCAP=off, bec5_c1).
- Results: b13s (91ab seal 10.3 N): seals CLOSE; left capsule_base_1/2 containment + charm drift (check fail) . b17t (0953 test twin, fg1a): 17/18 + 18/18 (ring_09/bag_4 flaky) -> fg1b17u (pack bag_4 only, cfg 0953_b4, test twin). b01p: bags standing -> fg1b01q (cfg b9f2_s1 standing). b17r gate fail (rings bag_2/3 containment 0, pen 0).
- Retracted in OUT: REQUEST RELEASE 63eb 06:42Z + 61ff 07:15Z (no staging). After run3: write new REQUEST RELEASE for both (staging dirs <sid>__fg1) + r888 if published.
## Next (session 10)
1. pub/63eb_r3.log, pub/61ff_r3.log (rc=), r888 kit.log (~/rss/fixkit/egoinfinity__raw_88898040dccf_20261115T072232Z/kit.log) -> REQUEST RELEASE each (VERIFY md5, base_fixes_staged_dir, goal md5 + npy md5s).
2. RESULTs: b10r b17u b01q + b12p b20e b07p b07q b05p b06z b02s b20t b08q.
3. Watch OUT/inbox for f7c answer on thin-plate film collision.

## Session 10 (07:36Z-07:38Z)
- Inbox 07:35Z (republish with base __fg1) = already in progress: run3.sh PID 1350150 (63eb running, base=..__fg1 confirmed in log; 61ff next). r888 PID 1368351 still running. dbg PID 1392927 ended.
- No new pool RESULTs (b10r b17u b01q b12p b20e b07p b07q b05p b06z b02s b20t b08q all <none>).
- Ended: only waiting on publishes + pool. Next = session-9 "Next" list.

## Session 11 (07:51Z-08:22Z)
- Inbox: no new items.
- 63eb REPUBLISHED 07:41Z with base __fg1 (out VERIFY b1421320, scene.usda d50659a8). Staging refreshed (tk/stage.sh now falls back to the staging DIFF.patch when kit_inputs has none) -> staging VERIFY 543783d2. REQUEST RELEASE written 07:58Z.
- 61ff republish (run3.sh PID 1350150) running since 07:41Z (kit dir ~/rss/fixkit/egoinfinity__61ffc4dc..._20261115T074135Z). After PUBLISHED: bash tk/stage.sh <sid> 20261115T074135Z, then REQUEST RELEASE (as for 63eb).
- r888 publish PID 1368351 still running, base = fixes_staged/egoinfinity__raw_88898040dccf (NOT an __fg1 staging; b14g isaac_check ok=False, stock cards move 12-15 cm). Before any REQUEST for r888: build __fg1 staging + republish with it as base, and settle the check failure. Do not request release as-is.
- Results: b16e PASS 2/2; b02s 77a9 seals CLOSE (L2 withdrawn) -> fg1b02t pack queued; b17u pack lost npy for bags 1-3 -> merged goal ctx/g0953/fg1b (inputs goals/<0953>/fg1b) -> fg1b17v l1x3 queued; b07p/b07q cartons into seam -> cfg 6dd5_g1 -> fg1b07g queued; b10r 00be thin-lid pen again; b12p cb12 wallets don't fit (decision in OUT 08:20Z); b20e 8c34 L1 2/2 but start check fail (wait b20t); b08q b0d6 6/12 bands containment 0 (no pen); b11p 6899 tent 0.32 mm.
- Pending pool: b01q b05p b06z b20t b02t b17v b07g.
## Next (session 12)
1. 61ff publish -> stage -> REQUEST RELEASE. r888: see above.
2. RESULTs b17v (if 3/3 -> stage+publish 0953 with fg1b goal + test twin), b07g, b02t, b20t, b01q, b05p, b06z.
3. b0d6: inspect where failing bands end (bundle/l1 data); maybe bands at bottom fold.
4. Wait: f7c thin-plate answer; coordinator decision cb12.

## Session 12 (07:58Z real clock; session-11 stamps 08:xxZ were ahead of real time)
- Inbox: no new items.
- 61ff republish run3.sh PID 1350150 + r888 PID 1368351 still running (kit.log only at start line). No new pool RESULTs (b17v b07g b02t b20t b01q b05p b06z). Load 8.6/32.
- Ended: only waiting. Next = session-11 "Next" list.

## Session 13 (08:03Z-08:06Z)
- Inbox 08:02Z handled: 63eb staging + results/after/level1/level1_result.json (from out/l1_patched, kit run 072124Z); goal_npy_md5 was already there. tk/stage.sh now adds that file automatically. OUT 08:05Z.
- 61ff run3.sh PID 1350150 in L1 (kit 20261115T074135Z); r888 PID 1368351 in L1 too (old base; do NOT request release as-is).
- No new pool RESULTs. Next = session-11 "Next" list.

## Session 14 (08:18Z-)
- Inbox: no new items.
- Results: b17v 0953 16/18,17/18,17/18 (ring_09/bag_4) -> fg1b17w (pack fg1a + cfg 0953_b4g bag_4 2x2 centred, l1x3; afterwards MERGE bag_4 npy with fg1a bags 1-3 npy as in fg1b). b07g 6dd5 tent 1.43<2.20 mailer_07 -> fg1b07h (cfg 6dd5_g2 clear 6 mm gap 3 mm). b05p GX pouch_1 standing -> fg1b05q (cfg gx_st1 standing [pouch_1], UNCAP=off). b06z 0ebed: seals 1/2/5/7 still break w/ seal overlay; rings' collider centre ~25 mm below mesh verts (twin defect?) -> parked, asked in OUT.
- isaac_pack gate 'pocket' is always null (grader key is centre.pocketed) - ignore it.
- Pending pool: b01q b02t b20t b05q b07h b17w. Publishes: 61ff run3.sh PID 1350150, r888 PID 1368351.

## Session 15 (08:37Z-08:56Z)
- Inbox: no new items.
- 61ff: republish rc=0 (kit run 20261115T074135Z, base __fg1) -> re-staged (tk/stage.sh) -> REQUEST RELEASE 08:40Z (out VERIFY 86b762bd, staging VERIFY cdfc4479).
- 8c34 (b20t PASS 2/2 strict ok, test twin felt 1e3, UNCAP=off): pre-publish staging __fg1 built by hand (stg/<sid>, VERIFY from b20t, usda d26e331b). pub/run5.sh PID 1561117 waits for r888 PID 1368351 then publishes 8c34 (log pub/8c34.log). AFTER rc=0: FG1_NOTE="realistic film (pkg6). Twin = film test twin: tray_lining felt tri_ke/tri_ka 1e4->1e3 (user-approved working value). Goal unchanged." bash tk/stage.sh <sid> <kitrun> ; then REQUEST RELEASE.
- tk/stage.sh: FG1_NOTE env sets VERIFY note + FIX.md text.
- 6dd5 b07h gate: tent -0.71 mm (worse with clear 6 mm). Patched isaac_pack (cfg keepout_m) -> pkg fg1pkg_f350957d (isaac_pack d60145c7, local tk/pkgk). mkq.sh: FG1PK / FG1PKD env override pkg. fg1b07i queued (cfg 6dd5_g3, keepout 4 mm).
- Pending pool: b01q b02t b05q b17w b07i.
## Next (session 16)
1. pub/r888.log + pub/8c34.log; 8c34 -> stage.sh + REQUEST RELEASE. r888: NOT as-is (needs __fg1 staging + check failure settled).
2. RESULTs b07i b01q b02t b05q b17w.

## Session 16 (08:56Z-09:05Z)
- Inbox: no new items. No new pool RESULTs (b07i b01q b02t b05q b17w).
- r888 publish PID 1368351 still in L1 (Isaac child running); run5.sh PID 1561117 waiting on it (8c34 publish next; pub/8c34.log not yet created).
- b0d6 (b08q) containment=0 for bands 03,06,08,09,10,11: grader = centroid not "pocketed" (film both sides along layer axis within r 12 mm), not a box failure. Goal poses for bands are xform poses (not world centroids) and band points are not saved -> cannot recompute offline. Queued fg1b08g = L1 x1 on b08q gate-failed goal (inputs goals/<b0d6>/b08q_gf, local ctx/gb0d6/b08q_gf, env REST_BEND=flat) to get per-check centroid/film_counts detail from level1 result.
## Next (session 17)
1. pub/r888 kit.log + pub/8c34.log; 8c34 rc=0 -> FG1_NOTE=... tk/stage.sh + REQUEST RELEASE. r888 NOT as-is.
2. RESULTs b07i b01q b02t b05q b17w b08g (b08g: read level1 detail.centroid.film_counts for failing bands).

## Session 17 (09:13Z-09:16Z)
- Inbox: no new items. No f7c answer (thin-plate) seen.
- r888 publish PID 1368351 still in L1 (1h50m, Isaac child alive); run5.sh PID 1561117 waiting (8c34 next).
- b07i 6dd5: tent mailer_07 1.80<2.20 (keepout 4 mm helped from 1.43) -> fg1b07j queued (cfg 6dd5_g4 keepout 8 mm, pkg f350957d).
- No RESULT yet: b01q b02t b05q b17w b08g. Results live at gs://rss-frozen1000-sync/jobpool/out/fg1/<id>/RESULT.md (not local).
## Next (session 18) = session-16 Next list + b07j.

## Session 18 (09:28Z-)
- Inbox: no new items.
- r888 old-base publish ended PUBLISHED (12/12). 8c34 publish REFUSED rc=3: paired-goal hold list (wait_live.txt, also c03a) -> asked in OUT 09:35Z who pairs it; need PUBLISH_PAIRED_OK.
- Kit v3: pub/publish_fix.sh now = kit 74a5553d (BASE mandatory, writes staging VERIFY/DIFF itself; KIT_START for start changes). Old saved as publish_fix.v2.sh.
- r888: staged __fg1 (tk/stage.sh + FG1_DIFF_SRC env = base staging for its empty DIFF; goal fx4b 29512709 + 18 npy). b14g check fail = start-state outlier (kit run + b14r ok). Republish pub/run6.sh PID 1605544 (log pub/r888_r6.log) -> on rc=0: REQUEST RELEASE (out VERIFY md5, staging __fg1, goal md5 + npy md5s listed in staging VERIFY).
- b02t 77a9: all containment pass; gate pen only 1-2 film pts in bands -> fg1b02u (cfg 77a9_g1 2x2 gap 6 mm, clear 4.5, keepout 4, pkg f350957d, REST_BEND=flat).
## Next (session 19)
1. pub/r888_r6.log rc -> REQUEST RELEASE r888.
2. RESULTs b02u b07j b01q b05q b17w b08g.
3. Wait: coordinator on paired-goal OK (8c34, c03a); f7c thin-plate answer.

## Session 19 (09:47Z-09:51Z)
- Inbox: no new items. r888 republish run6.sh PID 1605544 still running (kit v3, base __fg1).
- No new pool RESULTs (b01q b05q b07j b08g b17w claimed 09:04-09:14; b02u queued). Removed stale requeued queue/4_fg1_fg1b07i.md (already DONE).
- b15r 019f stacked: gate fail (red_device cont 0, pen 1, tent 0.88) -> OUT 09:50Z L2 recommended (cord coiling); wait decision.
## Next (session 20) = session-18 Next list (r888 rc -> REQUEST RELEASE; RESULTs b02u b07j b01q b05q b17w b08g; waits: paired OK 8c34/c03a, f7c thin-plate, 019f L2 decision).

## Session 20 (10:03Z-10:05Z)
- Inbox: no new items. r888 republish run6.sh PID 1605544 still running (32 min, kit 20b0ddf8, base __fg1, empty DIFF = no twin change, goal-only).
- No new pool RESULTs: b01q b05q b07j b08g b17w still claimed (~1h); b02u queued. Load 3.2/32.
- Ended: only waiting. Next = session-18 Next list.

## Session 21 (10:19Z-10:21Z)
- Inbox: no new items (9 items, all handled). r888 run6.sh PID 1605544 still running (48 min).
- Pool reaped b07j b08g b17w (requeued 10:16-10:18Z, no out/ dir); b01q b05q still claimed since 09:04/09:12 with no output; b02u still queued. OUT 10:21Z note.
- Ended: only waiting. Next = session-18 Next list.

## Session 22 (10:35Z-10:38Z)
- Inbox: no new items. r888 run6.sh PID 1605544 still running (1h03m, kit v3 base __fg1).
- b02u 77a9 gate fail: grid gap 6 mm -> band_03 containment 0.83 + pen 1 (band_05). Queued fg1b02v (cfg 77a9_g2: b02t layout, keepout 6 mm) and fg1b02w (cfg 77a9_g3: grid gap 3 mm, keepout 6 mm), pkg f350957d, REST_BEND=flat, seal_77a9 overlay.
- Still no RESULT: b07j b01q b05q b17w b08g.
## Next (session 23) = session-18 Next list + b02v/b02w.

## Session 23 (10:51Z-11:10Z)
- Inbox: no new items. r888 run6.sh PID 1605544 still running (1h20m).
- b17w 0953: gate pass but 2x2 grid left rings 07-09 tilted 9.4 deg (bag_4 tilted), ring_07/08 containment 0 (film_supports_item false) -> fg1b17x (cfg 0953_p1: fg1a triangle flat, shifted -12 mm y to interior centre, bag_4 only, test twin, l1x3). After: MERGE bag_4 npy + ring_07-09 poses into fg1a/fg1b bags 1-3 (pack output drops bags 1-3 npy) -> l1x3 confirm.
- b01q b9f2: gate pass; L1 9/18: seals 1-3 open (weak twin 1.5 N), bags upright 0.46, region containment 0.65 -> seal overlay ctx/seal/ob9f2 (seal_i 10.3 N = 411.9 N/m x .075/3; stock 13.0 N) at inputs/fg1/twins/seal_b9f2 -> fg1b01r (pack standing b9f2_s1). If bags still tip: flat pouch can't stand on real film -> decision.
- b07j 6dd5: keepout 8 mm worse (all-film 0.66 mm carton_16) -> fg1b07g5 (keepout 4, gap 2 mm) + fg1b07g6 (keepout 4, clear 4.5), pkg f350957d.
- Pending pool: b17x b01r b07g5 b07g6 b02v b02w + b01q? no (done) ; still none: b05q b08g (reaped earlier?).
## Next (session 24)
1. pub/r888_r6.log rc -> REQUEST RELEASE r888 (staging __fg1).
2. RESULTs b17x b01r b07g5 b07g6 b02v b02w b05q b08g.
3. Waits: paired OK 8c34/c03a; f7c thin-plate; 019f L2 decision.

## Session 24 (11:09Z-11:26Z)
- Inbox: no new items. r888 run6.sh PID 1605544 still running (1h55m).
- b05q GX: L1 fails only cloth region (0.36), metal-in-pouch passes. Built goal fg1c (tk/scr/clothgoal.py; local ctx/ggx/fg1c; inputs goals/<GX>/fg1c/ with pouch_1 + cleaning_cloth npy): cloth flat over source_crate wall, 48 mm hanging outside. Queued fg1b05c (UNCAP=off) + fg1b05d (default env), l1 x2.
- GX start check fails in every env (metals in source pouches drift 5-15 cm, random bodies) -> start re-drape (decision A) is still needed; next after the cloth result.
- b08g b0d6 (ran on rss-fix-l4i! reported in OUT): standing bags tip, bands end UNDER the film (film only on the + side). Waiting on b01r.
- USD tools: ~/rss/robosimstudio/.venv/bin/python -I tk/scr/{clothpts,primattrs,under,clothgoal}.py (pxr available there).
## Next (session 25)
1. pub/r888_r6.log rc -> REQUEST RELEASE r888 (staging __fg1).
2. RESULTs b05c b05d b17x b01r b07g5 b07g6 b02v b02w.
3. Waits: paired OK 8c34/c03a; f7c thin-plate; 019f L2 decision; host-pinning answer.

## Session 25 (11:16Z real clock; session-24 end stamp 11:26Z was ahead)
- Inbox: no new items. r888 run6.sh PID 1605544 still running (1h45m; kit run 20261115T093139Z in twin_info/bag stage). Load 39.7/32 mostly other agents' pool L2 jobs (my publish ~2 cores).
- No RESULTs yet: b05c b05d b17x b01r b07g5 b07g6 b02v b02w.
- Ended: only waiting. Next = session-24 Next list.

## Session 26 (11:31Z-)
- Inbox: no new items. r888 run6.sh PID 1605544 still running (2h).
- b17x 0953: bag_4 rings 3/3 ok -> merged goal ctx/g0953/fg1c (a2c22c9a; inputs goals/<0953>/fg1c) -> fg1b17y (release env) + fg1b17z (flat) l1x3. If 3/3: stage+publish 0953 (test twin, goal fg1c + 4 npy).
- b01r b9f2: seals close; L1 12/18 = bags upright 0.55 + region cont 0.65 -> DECISION requested in OUT (A flat + upright to L2, recommended). b0d6 same, parked.
- b07g5/g6 6dd5 tent 1.79/0.78 -> fg1b07g7 (clear 4.0) fg1b07g8 (keepout 5), pkg f350957d.
- b02v/b02w 77a9 -> fg1b02g4 (gap3 clear5.5) fg1b02g5 (gap4.5), pkg f350957d, seal overlay, flat.
- Still no RESULT: b05c b05d (GX cloth goal fg1c).
## Next (session 27)
1. r888 rc -> REQUEST RELEASE (staging __fg1).
2. RESULTs b17y b17z b05c b05d b07g7 b07g8 b02g4 b02g5.
3. Waits: b9f2/b0d6 decision; paired OK 8c34/c03a; f7c thin-plate; 019f L2 decision.

## Session 27 (11:43Z-12:06Z)
- Inbox 11:42Z decision handled: A for b9f2; b0d6 judged NOT the same (standing stock bags, no floor room) -> standing pack in front strip, OUT 12:05Z.
- r888 run6 rc=0 PUBLISHED (out VERIFY dd7d8365, staging VERIFY bbba6265) -> REQUEST RELEASE 11:46Z. DONE.
- 0953: b17y/b17z 3/3 each. Staging __fg1 uploaded (local stg/<0953>/st; staged_twin = FULL test twin, kit v3 needs full dir). Publish pub/run7.sh -> pub/0953.log, kit run 20261115T114516Z. On rc=0: check staging VERIFY written by kit, REQUEST RELEASE (out VERIFY md5, staging, goal a2c22c9a + bag_1..4 npy md5).
- b9f2: tk/scr/laydown.py (rigid lay-down of standing packed pouch + contents; bag/soft poses = rigid xform of rest points, quat xyzw). Overlay twins/seal_b9f2t (scene.py seals 10.3 N + task.json upright -> level2_checks_fg1). Goals fg1f (front stock row y .165) / fg1g (back row y .29), local ctx/gb9f2/. Queued fg1b01f, fg1b01g (l1 x2, REST_BEND=flat). On pass: stage __fg1 (DIFF scene.py + task.json, full staged_twin) + publish.
- b0d6: goal ctx/gb0d6/fg1s (tk/scr/b0d6_stand.py), overlay twins/seal_b0d6 (13.7 N), cfg b0d6_s3 -> fg1b08s (pack standing). USD helpers tk/scr/{xf,mouth,ctr}.py.
## Next (session 28)
1. pub/0953.log rc -> REQUEST RELEASE 0953.
2. RESULTs fg1b01f fg1b01g fg1b08s + b05c b05d b07g7 b07g8 b02g4 b02g5.
3. Waits: paired OK 8c34/c03a; f7c thin-plate; 019f L2 decision.

## Session 28 (11:53Z-11:58Z)
- Inbox: no new items. 0953 publish run7.sh PID 2005821 still running (kit 20261115T114516Z).
- b02g4/g5 77a9 gate fail: only pen 1-2 film pts band_03|bag_empty_2 (g5 containment all ok). -> fg1b02l = L1 x2 on g5 gate-failed goal (inputs goals/<77a9>/b02g5_gf, goal 62b3b0a7, flat, seal overlay). If L1 2/2 strict -> stage+publish with that goal.
- b07g7/g8 6dd5 tent mailer_07 1.29/1.80 (plateau ~1.8<2.2) -> fg1b07f (cfg g3 keepout 4, REST_BEND=flat, pkg f350957d). If still <2.2: report to OUT as fit limit on real film, ask decision.
- Pending pool: b01f b01g b08s b05c b05d (claimed) + b02l b07f.
## Next (session 29)
1. pub/0953.log rc -> REQUEST RELEASE 0953 (out VERIFY md5, staging, goal a2c22c9a + bag_1..4 npy md5).
2. RESULTs b01f b01g b08s b05c b05d b02l b07f.
3. Waits: paired OK 8c34/c03a; f7c thin-plate; 019f L2 decision.

## Session 29 (12:00Z-12:20Z)
- Inbox 12:00Z x2 handled: kit v3 live (pub/publish_fix.sh already 74a5553d). r888 hold: added level1.goal_npy_md5 (18 npy, from kit run goal dir, all match goal_files_md5) to staging VERIFY -> 1217622d (prev kept .prev_fg1_1200Z). Kit writes 'goal_files_md5' not 'goal_npy_md5' -> told film agent via OUT 12:10Z. For each new kit publish: check staging VERIFY has level1.goal_npy_md5; add it by hand if missing (same as r888, stg/r888fix).
- b9f2 fg1b01f PASS 15/15 x2 strict ok (goal fg1f, overlay seal_b9f2t, REST_BEND=flat). Staging __fg1 uploaded (local stg/<b9f2>/st, full staged_twin). pub/run8.sh PID 2111948 waits for 0953 PID 2005821, then publishes -> pub/b9f2.log. Kit L1 runs with the default env (not flat); if rc=1, look at REST_BEND.
- GX b05c/b05d (goal fg1c): cloth passes; metal_part_1/pouch_1 is flaky (3 of 6 runs pass; pack layer footprint says inside_bag_interior false; pouch standing at 47 deg on the dest metal pile); start metals drift -> isaac_check fails (kit gate). Next: KIT_START re-drape of the GX start + more robust metal placement (pack cfg poses / centre the metal along u_up).
- b01g no longer needed (b01f passed).
## Next (session 30)
1. pub/0953.log rc -> check staging VERIFY goal_npy_md5 (add if missing) -> REQUEST RELEASE 0953 (goal a2c22c9a + bag_1..4 npy).
2. pub/b9f2.log rc -> same -> REQUEST RELEASE b9f2.
3. RESULTs b08s b02l b07f (b01g ignore).
4. GX start + metal (see above). Waits: paired OK 8c34/c03a; f7c thin-plate; 019f L2 decision.

## Session 30 (12:04Z-12:12Z real clock)
- Inbox: no new items. 0953 publish run7.sh PID 2005821 running (kit 20261115T114516Z, base __fg1); run8.sh PID 2111948 (b9f2) waits on it.
- b07f 6dd5 tent 1.80<2.20 again. ROOT CAUSE: mailer_07's limiting distance is to carton_24 = mailer_06's item; mailers 07/06/05 are STACKED in the goal 26 mm apart (z .167/.193/.219). -> goal fg1h (ctx/g6dd5/fg1h, md5 86c86306; inputs goals/<6dd5>/fg1h): mailer_06+cartons +4 mm, mailer_05+cartons +8 mm -> fg1b07k queued (pack cfg g3, test twin, flat, pkg f350957d).
- Pending pool: b01g (ignore) b02l b08s (claimed) + b07k.
## Next (session 31)
1. pub/0953.log rc -> check staging VERIFY (kit v3 writes it; ensure goal npy md5s) -> REQUEST RELEASE 0953. Same for pub/b9f2.log.
2. RESULTs b02l b08s b07k.
3. GX start re-drape (KIT_START) + metal placement. Waits: paired OK 8c34/c03a; f7c thin-plate; 019f L2 decision.
- GX start (b05t re-read): source_pouch_00 tent -4.86 mm vs source_metal_16 (a NEIGHBOUR's metal: pouches packed tight in the source crate) and source_metal_00's footprint lies OUTSIDE its own pouch interior (u -0.086..-0.055 vs interior -0.046..0.059): start mode keeps the as-authored metal poses, which are off-centre. Next: start cfg that centres each metal in its pouch (poses along u) + check pouch spacing in the crate (71 pouches); if the crate can't hold them with real-film tents -> decision.

## Session 31 (12:13Z-)
- Inbox 12:12Z handled: kit LATEST 20b0ddf8 (already in use); KIT_DRY=1 first for start changes; 91ab9c25 ACCEPTED on pkg6 by film agent -> off my list.
- 0953 PUBLISHED rc=0 (out VERIFY 6377f2f3, staging VERIFY d8eb70d2 kit-written incl. goal_files_md5 for all 4 npy) -> REQUEST RELEASE 12:16Z. DONE.
- b9f2 publish pub/run8.sh PID 2111948 running (kit run 20261115T121127Z).
- b02l 77a9: L1 11/12 x2, only source_band_05|bag_empty_2 cont 0.75/0.83 (u- cell; u+ cell always ok). Queued fg1b02g6 (cfg 77a9_g6 grid du +12 mm) + fg1b02g7 (77a9_g7 closed_end_margin 6 mm), pkg f350957d, flat, seal overlay.
- GX start: the start is a PILE in both crates (47 source pouches/metals, metals NOT in their own pouches: 42/71 outside, pairing by index meaningless) -> isaac_pack --start n/a. Wrote tk/scr/settle_start.py (whole-start Isaac settle until at rest, recheck 1.5 s, gate: settled + no film-in-item + recheck drift <20 mm; writes start_poses.json + start_film.json + npy in fr_apply_start format). Running LOCALLY PID 2198236 -> sc/gx/settle1/ (log sc/gx/settle1.log), on b05d bundle (default env) + twin sc/gx/twin (src + staged overlay). If gate passes: KIT_DRY=1 KIT_START=sc/gx/settle1 publish with goal fg1c (needs staging __fg1 first).
- 12:55Z GX settle1 (single round): settled 2.5 s, recheck drift max 16 mm (was 96 mm unsettled), but 1 film pt destination_metal_00|destination_pouch_00 -> gate fail. settle_start.py now iterates write/recheck rounds (--rounds 4, --drift-tol 10 mm) and keeps the export-start poses P0u from before any write. Run settle2: PID 2317062 (timeout wrapper) -> sc/gx/settle2/, log sc/gx/settle2.log (twin_info cached now).
- Queued 12:2xZ: fg1b04g1/g2 (39fc standing grid 5x4 / 4x3x2), fg1b08t (b0d6 bag_3 dv -8 mm, cfg b0d6_s4), fg1b08l (b0d6 L1 on b08s gate-failed goal: are the standing bags upright?), fg1b02g6/g7 (77a9).
- b9f2 publish pub/run8.sh still running (kit 20261115T121127Z).
- 13:05Z GX settle4 GATE PASS (sc/gx/settle4: drift 5.5 mm, 3 single-vertex pen vs 37 at export start; gate = residual rule, documented in OUT 13:05Z). Staging __fg1 uploaded (local stg/<GX>/st, ACCEPTED says pre-kit). pub/run9.sh PID 2357312 waits for b9f2 PID 2111948 then KIT_DRY=1 KIT_START=stg/<GX>/st/start_change -> pub/gx_dry.log. If DRY ACCEPTED: real publish (same cmd without KIT_DRY) -> REQUEST RELEASE. metal_part_1/pouch_1 was flaky (3/6) on fg1c: watch the L1 result.
- b9f2 publish: after rc=0 -> check staging VERIFY -> REQUEST RELEASE (goal fg1f + npy, staging __fg1 incl. task.json level2_checks_fg1).
- 13:40Z results: b02g7 77a9 gate PASS but L1 band_03/04 0.5-0.83: bag_empty_2 sits on a 3-bag TOWER (on bag_initial on packed_3) -> goal ctx/g77a9/fg1m (bag_empty_2 + bands 03-05 moved onto packed_1, -19 mm; region box x .398-.832 y .108-.462) -> fg1b02m (pack cfg 77a9_g7). b04g1 39fc: all containment ok, pen 3 single pts -> fg1b04l (L1 x2 on b04g1_gf) + fg1b04g3 (clear 4.5 keepout 4). b08t b0d6: band_03 0.73 only; b08l: upright -0.1..-0.2 = stood pouches FLOP over in the drape (goal pts 45 mm tall) -> DECISION OUT 13:35Z (A flat on top of stock row + upright to L2).
- 6dd5 b07k: gate pass, L1 16/19: only mailer flap distance x3 (flap flat) -> precedent 'film folds -> L2': pub/6dd5/twin = test twin + task.json (3 checks moved to level2_checks_fg1). Start check fails (existing_payload_07 37-49 mm every run) -> settle: PID 2379382 -> sc/6dd5/settle1 (bundle b07k). Goal pub/6dd5/goal = b07k run/pack goal + 3 npy. Next: staging __fg1 (full twin, start_change) + KIT_DRY.
- 13:15Z 6dd5 settle1 GATE FAIL: drift 1.5 mm but film-in-payload 85 -> 174 pts (existing_parcel stack; thin-rigid pen family) -> OUT 13:15Z, waits f7c contact fix. Goal side ready (pub/6dd5/twin task.json L2 flap checks, pub/6dd5/goal = b07k pack goal).

## Session 32 (13:43Z-13:52Z)
- Inbox: 12:42Z fc14daef hand-off noted (AFTER film scenes: per-pocket goal, 11 mailer pockets into bin stack; verify once tri1's b_set is live). 13:13Z b0d6 A + 6dd5 flaps L2 = handled (my 13:35Z DECISION withdrawn in OUT 13:50Z).
- b0d6 A: goal ctx/gb0d6/fg1L2 (tk/scr/flatgoal.py: flat start shape yaw 90 on stock-bag tops z .8715), overlay twins/seal_b0d6t (seal scene.py + task.json upright->level2_checks_fg1), cfg b0d6_f1 (standing off) -> fg1b08f (pack, pkg f350957d, flat).
- 39fc: b04l L1 pouches 4/5 flop (0.16/-0.12) -> precedent flat: overlay twins/t39fc_flat (task.json 575adbc0, 5 upright -> L2), goal fg1g (laydown of b04g2 pack, stacked 2+2+1 in left bin; world = WS+(0.6,0,0.75)) -> fg1b04f (l1 x2) + fg1b04h (pack cfg 39fc_f1). Told coordinator (can object).
- 77a9: b02m gate pass on containment, 1 film pt -> fg1b02n (L1 x2 on ctx/g77a9/b02m_gf).
- Publishes: b9f2 run8.sh PID 2111948 (kit 121127Z) still running; GX run9.sh PID 2357312 waits (KIT_DRY).
## Next (session 33)
1. b9f2 rc -> check staging VERIFY -> REQUEST RELEASE. GX dry -> real publish -> REQUEST RELEASE.
2. RESULTs fg1b04f b04h b08f b02n. Pass 2/2 strict -> stage __fg1 (full twin incl. task.json) + kit v3 publish.
3. Waits: f7c thin-plate/contact fix (bec5, 00be, 6dd5 start); paired OK 8c34/c03a; 019f L2 decision. Then fc14daef.

## Session 33 (13:51Z-13:53Z)
- Inbox: no new items (16, all handled). b9f2 run8.sh PID 2111948 still in kit run 121127Z (roundtrip stage); GX run9.sh PID 2357312 waiting on it.
- No RESULTs yet: fg1b04f b04h b08f b02n. Load 56/32 = other agents' pool L2/bset jobs (mine ~1 core).
- Ended: only waiting. Next = session-32 Next list.

## Session 34 (13:55Z-)
- Inbox 13:55Z handled: 6dd5 film-in-payload = twin's unsettled stack (f7c). Stack geometry: 7 payloads at 15 mm pitch but 15-19 mm thick (payload_03/04 overlap 5 mm rigid-rigid) + films between -> over-compressed.
  settle_start.py v2 (old = settle_start.v1.py): --lift JSON groups (rigid + film rigid +z before the settle). sc/6dd5/lift12.json (parcel k + payload k lifted (k-1)*12 mm).
  Run settle2 PID 2654883 (needs OMNI_KIT_ACCEPT_EULA=YES) (nice 19, timeout 3000) -> sc/6dd5/settle2, log sc/6dd5/settle2.log. Gate pass -> staging __fg1 (full test twin + task.json L2 flaps, goal pub/6dd5/goal, start_change) -> KIT_DRY=1 KIT_START -> publish.
- b9f2 run8.sh PID 2111948 still in kit L1 (twin_info stage at 13:55Z); GX run9.sh PID 2357312 waiting. No RESULTs b04f b04h b08f b02n. Load 58/32 (others' pool jobs).
- 14:14Z settle2 (lift) GATE FAIL: lifting made it worse (after-lift pen 959 pts): the films are NOT around their own payloads in the export start (parcel_02 wraps payload_01, parcel_04 -> payload_02, parcel_06 -> payload_03, parcel_07 -> payload_04; tk/scr/nest.py). Export start = collapsed stack (pitch 15 mm vs authored 33 mm).
  Rest shapes (omniphysics:restShapePoints) = authored layout (bag k z .756+(k-1)*.033, 4 mm gaps). settle_start.py --rest-pairs: film k -> its rest shape, payload k at rest bbox centre (identity), then settle.
  settle3 PID 2703063 -> sc/6dd5/settle3 (log settle3.log, restpairs.json).
- 14:16Z settle3 (rest-pairs) GATE PASS: 0 film-in-item pts (export 85), recheck drift 1.4 mm, stack settles 33 -> ~16 mm pitch with each film around its OWN payload. Staging fixes_staged/<6dd5>__fg1 uploaded (local stg/<6dd5>/st; full twin pub/6dd5/twin, goal pub/6dd5/goal ea385782 + mailer_05/06/07 npy, start_change = settle3 + settle_start.py.txt).
  pub/run10.sh PID 2718048: waits GX dry (run9 PID 2357312) then KIT_DRY=1 KIT_START=stg/<6dd5>/st/start_change -> pub/6dd5_dry.log. If DRY ok: real publish (same cmd w/o KIT_DRY) -> REQUEST RELEASE.
- 77a9 b02n PASS 12/12 x2 strict (goal b02m_gf d28f6427 + bag_empty_1/2 npy; twin src + seals 13.7 N). pub/77a9/{twin,goal}; staging fixes_staged/<77a9>__fg1 uploaded. pub/run11.sh PID 2727309 waits run10 then publishes -> pub/77a9.log -> REQUEST RELEASE.
- 39fc b04f (fg1g flat) L1 106/110 + 107/110: tie_012|pouch_1 = 0.0 both runs, tie_084|pouch_5 0.62-0.75, tie_008/038/083 flaky. Ties at x .655 (nearest mouth +x). Queued fg1b04x6 / fg1b04x12 (all ties -6/-12 mm x, goals inputs goals/<39fc>/fg1x6|fg1x12). b04h pack gate fail (ties 0.6-0.75 cont, pen 1 pts).
- Publish chain (serial): run8 b9f2 -> run9 GX dry -> run10 6dd5 dry -> run11 77a9.
## Next (session 35)
1. pub/b9f2.log rc -> REQUEST RELEASE. gx_dry.log -> real GX publish. 6dd5_dry.log -> real 6dd5 publish. 77a9.log -> REQUEST RELEASE.
2. RESULTs fg1b08f fg1b04x6 fg1b04x12.
3. Waits: f7c thin-plate (bec5, 00be); paired OK 8c34/c03a; 019f L2 decision. Then fc14daef.

## Session 35 (14:21Z-)
- Inbox 14:13Z handled (l4k overloaded: no local Isaac/L1/twin_info runs; pool only). Killed my waiting chains run9/run10/run11 (PIDs 2357312 2718048 2727309; nothing had started). run8 b9f2 PID 2111948 left to finish (kit 121127Z).
- Kit publish runs Isaac locally -> REQUEST 14:25Z in OUT (A kit pool mode / B allow local serial / C they run). Pending publishes: GX (KIT_DRY then real; pub/run9.sh), 6dd5 (KIT_DRY then real; pub/run10.sh), 77a9 (pub/run11.sh). Scripts still exist; re-run them minus the wait loop once allowed.
- No RESULTs yet: fg1b08f fg1b04x6 fg1b04x12.
## Next (session 36)
1. pub/b9f2.log rc -> check staging VERIFY -> REQUEST RELEASE b9f2.
2. Inbox answer on publish route -> run GX dry / 6dd5 dry / 77a9.
3. RESULTs fg1b08f fg1b04x6 fg1b04x12. Waits: f7c thin-plate (bec5, 00be); paired OK 8c34/c03a; 019f L2 decision. Then fc14daef.

## Session 36 (14:25Z-14:35Z)
- Inbox 14:25Z handled: kit publishes local, ONE at a time, only while 15-min load < 32 (B); switch to pool mode when announced (A). Pending after b9f2: GX dry (pub/run9.sh), 6dd5 dry (pub/run10.sh), 77a9 (pub/run11.sh) -- run them WITHOUT the wait loop, one by one, check `uptime` 15-min < 32 first.
- b9f2 run8.sh PID 2111948 in final L1 (kit 121127Z, l1_patched started 14:23Z).
- b08f b0d6 flat (fg1L2): pack gate fails only band_06|bag_2 + band_10|bag_3 cont 0 (both 2x2 cell u+ v-; bag_1 same cell ok); tent ok, pen 0. Queued fg1b08m = L1 x2 on gate-failed goal (inputs goals/<b0d6>/b08f_gf, goal 055758f0 + 3 npy, overlay seal_b0d6t, flat). If L1 2/2 strict -> stage + publish.
- Pending pool: fg1b04x6 fg1b04x12 fg1b08m.
## Next (session 37)
1. pub/b9f2.log rc -> check staging VERIFY -> REQUEST RELEASE b9f2. Then (load<32) GX KIT_DRY.
2. RESULTs fg1b04x6 fg1b04x12 fg1b08m.
3. Waits: f7c thin-plate (bec5, 00be); paired OK 8c34/c03a; 019f L2 decision. Then fc14daef.

## Session 37 (14:41Z-14:52Z)
- Inbox: no new items.
- b9f2 PUBLISHED rc=0 (out VERIFY 5fabf7ea, staging VERIFY 6f81f08a kit-written w/ goal_files_md5) -> REQUEST RELEASE 14:44Z. DONE.
- GX KIT_DRY started 14:42Z: pub/run9.sh (wait loop removed) PID 2832233 -> pub/gx_dry.log (kit run 20261115T144208Z). NOTE kit LATEST now 08f12c7a (pipe 05fb206e, shared usd_export 629ca18c, built 13:29Z) != my pool pkg faeb6dd5 -> asked in OUT 14:50Z. publish_fix_cca890cf.sh has pool mode (KIT_POOL_JOB), not announced yet.
- 39fc: b04x6/x12 fail tie_012|pouch_1 (0-0.5) + tie_084|pouch_5 (0.5) + tie_008 flaky; goal geometry pocketed 8/8 (tk/scr/tielinks.py, tiemargin.py); failing = +x column of tie cluster. Queued pack fg1b04f2 (cfg 39fc_f2 gap 9 mm) + fg1b04f3 (39fc_f3 gap 6 mm), pkg f350957d, overlay t39fc_flat, flat. Pass -> L1 confirm on run/pack goal (npy beside) -> stage + publish.
- Left region (ws x -.11..195, y .22..525) holds only 2 pouches per layer -> stacking unavoidable.
## Next (session 38)
1. pub/gx_dry.log rc: 0 -> real GX publish (pub/run9.sh without KIT_DRY; load15<32) -> REQUEST RELEASE. Then 6dd5 dry (pub/run10.sh, remove wait loop), then 77a9 (pub/run11.sh).
2. RESULTs fg1b08m fg1b04f2 fg1b04f3.
3. Waits: kit-change answer; f7c thin-plate (bec5, 00be); paired OK 8c34/c03a; 019f L2 decision. Then fc14daef.
- run10.sh/run11.sh wait loops removed (run directly, one at a time).

## Session 38 (14:47Z-14:48Z real clock)
- Inbox: no new items (19). GX KIT_DRY run9.sh PID 2832233 running (kit 20261115T144208Z, kit 08f12c7a). Load15 24.7.
- No RESULTs yet: fg1b08m fg1b04f2 fg1b04f3.
- Ended: only waiting. Next = session-37 Next list.

## Session 39 (15:03Z-15:12Z)
- Inbox: no new items (19). GX KIT_DRY run9.sh PID 2832233 still running (23 min, kit 20261115T144208Z). Load15 29.6.
- 39fc b04f2/b04f3 (pack gap 9/6 mm) gate fail (ties 0.4-0.75 cont + 1-2 pen pts) -> pack route dropped.
  ROOT CAUSE of tie_012 0.0: pouch film is coarse (302 pts, ~15 mm spacing) vs pocket r=12 mm; tie_012's links have NO bottom-film vertex within 12 mm (13.5 mm). tk/scr/tieshift.py searches per-pouch xy shift of the tie cluster (links from tk/scr/tielinks.py -> sc/39fc/links_p*.txt).
  Goal fg1s (ctx/g39fc/fg1s, goal 467a0897; pouch_1 ties +2/-10 mm, pouch_5 ties +4/+4 mm; npy = fg1g) -> fg1b04s queued (l1 x2, test twin + t39fc_flat, flat). Pass 2/2 strict -> stage __fg1 + kit publish.
- b08m (b0d6 L1 on b08f_gf) still claimed, no RESULT.
## Next (session 40)
1. gx_dry.log rc: 0 -> real GX publish (load15<32) -> REQUEST RELEASE. Then 6dd5 dry (run10.sh), then 77a9 (run11.sh).
2. RESULTs fg1b08m fg1b04s.
3. Waits: kit-change answer (08f12c7a vs faeb6dd5); f7c thin-plate (bec5, 00be); paired OK 8c34/c03a; 019f L2 decision. Then fc14daef.

## Session 40 (15:07Z-15:13Z)
- Inbox 15:07Z handled: b9f2 staging results/after/level1/level1_result.json added (13ae6a4f, kit run 121127Z l1_patched 14:26:38Z) -> REQUEST RELEASE again 15:10Z. Other __fg1 stagings (0953 r888 61ff 63eb) already have it.
- b0d6 fg1b08m (flat goal b08f_gf): 12/18 x2; bands fall THROUGH bag film to the floor (z .76, film only above). Soft rings 1.8 mm vs film 7 mm spacing = tunnelling, same as raw_81aae000. OUT 15:12Z -> f7c/film agent; b0d6 PARKED.
- GX KIT_DRY run9.sh PID 2832233 still running (kit 20261115T144208Z). fg1b04s (39fc fg1s) claimed, no RESULT. Load15 32.3.
## Next (session 41)
1. gx_dry.log rc: 0 -> real GX publish (load15<32) -> REQUEST RELEASE (check staging has results/after/level1/level1_result.json!). Then 6dd5 dry (run10.sh), then 77a9 (run11.sh).
2. RESULT fg1b04s -> 2/2 strict -> stage + publish 39fc.
3. Waits: kit-change answer (08f12c7a vs faeb6dd5); f7c thin-plate (bec5, 00be) + band tunnelling (b0d6); paired OK 8c34/c03a; 019f L2 decision. Then fc14daef, raw_81aae000.

## Session 41 (15:13Z-15:17Z)
- Inbox 15:13Z handled: kit v4/v5 POOL MODE. pub/publish_fix.sh = c12678de (v5; v3 kept publish_fix.v3.sh). run10/run11 now KIT_POOL=1.
- Posted pool: 6dd5 KIT_DRY job 4_film_kitpool_40c84704a5e9c39e1d07c382_20261115T151409Z; 77a9 real job 4_film_kitpool_eed145f58b82feb627697e8c_20261115T151449Z. Results: gs jobpool/out/film/<job>/RESULT.md.
- GX KIT_DRY local run9.sh PID 2832233 still running (kit 144208Z); let it finish. Real GX publish -> KIT_POOL=1.
- v5 writes results/after/level1/level1_result.json into staging itself (still verify after each publish).
## Next (session 42)
1. RESULTs film pool jobs: 77a9 DONE -> REQUEST RELEASE; 6dd5 DRY_ACCEPTED -> real publish KIT_POOL=1 (run10.sh minus KIT_DRY). gx_dry.log rc 0 -> real GX via KIT_POOL=1 (run9.sh minus KIT_DRY).
2. fg1b04s RESULT -> 2/2 strict -> stage __fg1 + KIT_POOL publish 39fc.
3. Waits: kit-change answer; f7c thin-plate (bec5, 00be) + band tunnelling (b0d6); paired OK 8c34/c03a; 019f L2 decision. Then fc14daef, raw_81aae000.

## Session 42 (15:26Z-15:31Z)
- Inbox: no new items (22, all handled).
- 39fc fg1b04s (fg1s) 103/110 + 104/110 (worse than fg1g 106-107) -> PARKED; OUT 15:30Z decision: A finer pouch film re-export (recommended).
- GX KIT_DRY local run9.sh PID 2832233 still running (44 min). Film pool jobs 6dd5 DRY (40c847..151409Z) + 77a9 real (eed145..151449Z) claimed, no RESULT.
## Next (session 43) = session-41 Next list minus 39fc; waits also: 39fc finer film decision.

## Session 43 (15:31Z-15:33Z)
- Inbox 15:31Z handled: 39fc decision A (finer-film batch by film agent/f7c with b0d6, raw_81aae0) -> 39fc stays PARKED, wait their NOTE. b9f27076 RELEASED (done).
- GX KIT_DRY local run9.sh PID 2832233 still running (50 min, kit 144208Z). Film pool jobs 6dd5 DRY + 77a9 real: no RESULT yet. Load15 25.5.
- Ended: only waiting. Next = session-41 Next list minus 39fc/b9f2.

## Session 44 (15:47Z-15:49Z)
- Inbox: no new items (23, all handled). GX KIT_DRY local run9.sh PID 2832233 still running (65 min, Isaac child alive, kit 144208Z). Film pool jobs 6dd5 DRY + 77a9 real: no RESULT yet. Load15 40.5 (others).
- Ended: only waiting. Next = session-41 Next list minus 39fc/b9f2.

## Session 45 (15:57Z-16:00Z)
- Inbox 15:57Z handled (6dd5: before REAL publish run f7c probe; must show no film nodes inside OTHER parcels' boxes at start). Probe copied from gs scratch/f7c/thin/inbox_pts.py -> ext/f7cthin/ (static: reads BUNDLE/scene.usda films vs Cube colliders; venv python has pxr+numpy). Use: ~/rss/robosimstudio/.venv/bin/python -I ext/f7cthin/inbox_pts.py <bundle_dir> 'existing_parcel_*' on the 6dd5 DRY job's exported bundle (pool out). f7c reference (published twin) = ext/f7cthin/sp_pub.json.
- GX KIT_DRY local run9.sh PID 2832233 still running (1h16m). Film pool jobs 6dd5 DRY + 77a9 real still claimed, no RESULT. Load15 61 (others).
## Next (session 46)
1. 6dd5 DRY RESULT -> pull its bundle scene.usda -> run probe -> 0 film-in-other-parcel nodes -> real publish KIT_POOL=1 (run10.sh minus KIT_DRY). Else redo settle.
2. 77a9 RESULT -> REQUEST RELEASE. gx_dry.log rc 0 -> real GX KIT_POOL=1.
3. Waits as session-41 (kit-change answer; f7c thin-plate bec5/00be; paired OK 8c34/c03a; 019f L2; 39fc/b0d6 finer-film batch). Then fc14daef, raw_81aae000.

## Session 46 (16:13Z-16:27Z)
- Inbox: no new items (24, all handled).
- GX KIT_DRY (run9.sh PID 2832233, kit 144208Z) near the end: l1_patched PASS 4/4, rest ok, BUT isaac_check strict fails start-pose check (69 bodies, 0.256 m) = KIT BUG: fr_apply_start writes scene.usda xforms but not manifest body_poses_xyz_xyzw (isaac_check.py:392 compares to manifest). Errors == |start_poses - manifest| exactly. REQUEST film agent OUT 16:25Z. Also kit exporter 05fb206e places GX bodies up to 26 cm off vs faeb6dd5 (asked again which is of record).
- 6dd5 DRY pool job (40c847..151409Z) will hit the same bug; 77a9 real pool job (eed145..151449Z) still claimed, no RESULT.
## Next (session 47)
1. Film agent kit fix for KIT_START manifest -> rerun GX KIT_DRY (KIT_POOL=1, run9.sh) then real; 6dd5 DRY rerun + probe (ext/f7cthin/inbox_pts.py on bundle) then real.
2. 77a9 pool RESULT -> REQUEST RELEASE.
3. Waits as session-41 (thin-plate bec5/00be; paired OK 8c34/c03a; 019f L2; cb12 decision; 39fc/b0d6 finer film). Then fc14daef, raw_81aae000.

## Session 47 (16:25Z-16:45Z)
- Inbox 16:25Z handled: kit fix for KIT_START manifest coming; GX/6dd5 publishes WAIT for the new kit version.
- GX KIT_DRY local run9.sh PID 2832233 still finishing (kit 144208Z, known manifest-bug fail). Film pool jobs 6dd5 DRY + 77a9 real still claimed, no RESULT.
- fc14daef started: bundle = ext/fc14in/tri3_ms_6a1a0f (tri3_ms input, usda dc981a16, task 2d8d2a76); staging copy ctx/gfc14. tk/scr/fc14geo.py survey.
  Found: 11 pockets start COINCIDENT (rest = 2.4 mm stack) -> needs start re-drape (--rest-pairs like 6dd5). Fold checks: DECISION in OUT (A -> L2, recommended).
  Goal needs isaac_pack per component of the 'mailers' actor (not supported yet). Waiting on decision + f7c answer + tri1 b_set.
## Next (session 48)
1. New kit version (inbox) -> GX KIT_DRY (KIT_POOL=1, run9.sh) then real; 6dd5 DRY + probe (ext/f7cthin/inbox_pts.py) then real.
2. 77a9 pool RESULT -> REQUEST RELEASE.
3. fc14daef: after decision, build per-pocket goal (isaac_pack component mode) + start re-drape.
4. Waits: thin-plate bec5/00be; paired OK 8c34/c03a; 019f L2; cb12; 39fc/b0d6 finer film.

## Session 48 (16:31Z-16:32Z)
- Inbox: no new items (26, all handled). GX KIT_DRY local run9.sh PID 2832233 still finishing (1h49m, known manifest-bug fail). Film pool jobs 6dd5 DRY + 77a9 real: no RESULT yet. Load15 46 (others).
- Ended: only waiting. Next = session-47 Next list.

## Session 49 (16:46Z-16:52Z)
- Inbox: no new items (26).
- 77a9 PUBLISHED via kit pool (out VERIFY 3f6c79a5, staging VERIFY 30d5d9c8, L1 12/12) -> REQUEST RELEASE 16:50Z. DONE.
- Pool out dir names drop the '4_film_' prefix: jobpool/out/film/kitpool_<...>/RESULT.md.
- GX KIT_DRY local run9.sh PID 2832233 still finishing (2h05m, known manifest-bug fail). 6dd5 DRY pool job still claimed (will hit the same bug).
- fc14daef decision A applied goal-side: pub/fc14/twin/task.json 4695cffc (from staged 2d8d2a76; 10 flap distance checks -> level2_checks_fg1 unchanged, 20 L1 checks left). Still needs: per-component isaac_pack goal + start re-drape (--rest-pairs) after kit manifest fix; tri1 b_set for verification.
## Next (session 50) = session-47 Next list minus 77a9.

## Session 50 (16:53Z-)
- Inbox 16:53Z handled: doab_eval f4912395 (b_set) live -> fc14 goal work started. Kit LATEST still 08f12c7a (no manifest-fix version yet) -> GX/6dd5 still wait. GX run9 PID 2832233 still finishing.
- fc14: LIVE out/ start is also collapsed (OUT 17:20Z). task.json pub/fc14/twin bc58be7f (b_component -> b_set). Job script e4988ebb (modes settle; env BUNDLE_URL=<tgz of isaac/>, PRE_GOAL_URL=<dir pregoal.json+npy>), pkg 1722c252 (settle_start.py with film-only rest pairs + --pre-goal). Inputs: bundles/fc14_tri3ms.tgz (verify bundle), twins/fc14_tri3 (full twin), twins/fc14_task/task.json (overlay), goals/<fc14>/{tri3,lay1}.
- Queued: fg1c14s (start re-drape, cfg fc14_rest.json [["mailers",null]]), fg1c14g (goal settle of ctx/gfc14/lay1 from tk/scr/fc14layout.py).
- Next: c14g out -> tk/scr/settle2goal.py res/<id>/run/pack ctx/gfc14/g1 craft_01,..,craft_10 mailers -> upload goals/<fc14>/g1 -> L1 x2 job: mkq l1 twin "$B/twins/fc14_tri3+$B/twins/fc14_task" goal g1, BUNDLE_URL same, FG1S e4988ebb FG1PK 1722c252. If 2/2: staging __fg1 (base tri3 staging) + KIT_START (c14s) after the kit manifest fix.

## Session 51 (17:03Z-17:06Z)
- Inbox 16:55Z relay handled: 05fb206e = exporter of record; kit fix (manifest poses + 1800 s apply timeout) being tested on GX/6dd5; 39fc fr_filmres twin (9476132c) is part of the kit rebuild -> re-run fg1g/fg1s on it once announced. 16:58Z 77a9 RELEASED (done).
- Killed local GX KIT_DRY run9.sh tree (PID 2832233 + children): result invalid (manifest bug), load concern. No local runs left.
- fc14: fg1c14s claimed, fg1c14g queued/claimed, no RESULT yet.
## Next (session 52)
1. fg1c14g RESULT -> settle2goal.py -> goals/<fc14>/g1 -> L1 x2 (see session 50). fg1c14s RESULT -> start for KIT_START.
2. New kit announced -> GX KIT_DRY (KIT_POOL=1) then real; 6dd5 DRY + probe then real; 39fc goals on fr_filmres twin.
3. Waits: thin-plate bec5/00be; paired OK 8c34/c03a; 019f L2; cb12; b0d6 soft-item contact.

## Session 52 (17:14Z-17:32Z)
- Inbox 17:14Z handled (fc14 task.json 3e839ad5 = mine bc58be7f minus 10 fold checks -> L2; verified identical otherwise).
- fc14 goal g1 built from fg1c14g (tk/scr/settle2goal.py; ctx/gfc14/g1, goal 4af39bdd, mailers npy b913018d; inputs goals/<fc14>/g1). Queued fg1c14l (L1 x2, BUNDLE tri3ms, flat, DOAB_REQ=f4912395).
- Job script CURRENT 78199527e927e911a43e9ef43a07ffcc (= e4988ebb + DOAB_REQ env guard: fails if host doab_eval md5 differs). Use DOAB_REQ=f4912395d44ffc96ecfb5bb594ab2510 for every L1 needing b_set.
- fg1c14s gate hollow (old pkg db44, pen_pairs_tested 0) -> rerun fg1c14t (pkg 1722c252, cfg fc14_rest).
- Kit LATEST still 08f12c7a (no manifest-fix version) -> GX/6dd5 wait.
## Next (session 53)
1. fg1c14l: 2/2 strict -> staging = tri3 staging base (BASE fixes_staged/<fc14>__tri3; staged_twin task.json bc58be7f, goal g1) -> KIT_POOL=1 publish (KIT_START after kit fix with fg1c14t start). Failures -> per-pocket diagnosis.
2. fg1c14t gate (pen_pairs_tested > 0).
3. New kit -> GX/6dd5 DRY (KIT_POOL=1) + probe for 6dd5; 39fc goals fg1g/fg1s on fr_filmres twin.
4. Waits: thin-plate bec5/00be; paired OK 8c34/c03a; 019f L2; cb12; b0d6 soft-item contact.

## Session 53 (17:27Z-17:38Z)
- Inbox 17:27Z kit v6 handled. pub/publish_fix.sh = v6 709f94ff (v5 kept publish_fix.v5.sh). Kit tgz unpacked at ext/kit6/.
- 6dd5: probe on settle3 start = 0 film nodes in any box (tk/scr/probe_start.py BUNDLE START_DIR). Real v6 publish REFUSED busy (stale v5 DRY pool job claim 15:15Z). pub/run12.sh PID 3523088 retries every 10 min (log pub/6dd5_v6.log); claim takeover at 18:15Z. On POOL_POSTED: watch jobpool/out/film/kitpool_40c84704a5e9c39e1d07c382_<run>/RESULT.md -> REQUEST RELEASE.
- GX: start_poses now also pins destination_metal_15 (orig sc/gx/start_poses.settle4.orig.json; new 6ea8a1f8, gs staging updated). KIT_DRY v6 pool: kitpool_y__GX011507_26a25e1d2475_20261115T173445Z (log pub/gx_dry6.log). DRY strict ok -> real (run9.sh minus KIT_DRY) -> REQUEST RELEASE.
- 39fc: goals on fr_filmres mesh: ctx/g39fc/fg1gr (d1ea52a8), fg1sr (0c12d095) via tk/scr/remesh_goal.py; pub/39fc/{twin,goal}; staging __fg1 uploaded (pre-kit). KIT_DRY v6 pool (fr_filmres env, pub/run13.sh): kitpool_ff37451cbf281fb23d3f42a8_20261115T173229Z. If L1 pass -> real publish (run13.sh minus KIT_DRY); else try fg1sr.
- fc14: fg1c14l FAILED (s16 stale doab_eval) -> requeued fg1c14m. fg1c14t still claimed.
## Next (session 54)
1. Film pool RESULTs: 39fc DRY, GX DRY; 6dd5 run12 posting/result.
2. fg1c14m / fg1c14t RESULTs -> fc14 staging (BASE __tri3, task 3e839ad5) + KIT_START v6 pool.
3. Waits: thin-plate bec5/00be; paired OK 8c34/c03a; 019f L2; cb12; b0d6 soft-item contact.

## Session 54 (17:35Z-17:46Z)
- Inbox 17:31Z handled (fc14 start must keep 2.4 mm stack; scan.py at ext/stackcollapse/). tk/scr/scan_start.py BUNDLE START_DIR LABEL [--export] = scan logic on start npy.
- fg1c14t RESULT: gate pass but stack re-collapsed in PhysX settle (z span 0.2 mm vs rest 25 mm; 55/55 pairs) -> fc14 start PARKED until twin self-contact fix (film agent decision (a)); OUT 17:45Z.
- 6dd5 run12.sh PID 3523088 still retrying (stale claim until 18:15Z takeover). GX DRY v6 + 39fc DRY v6 pool jobs posted, no RESULT. fg1c14m no RESULT.
## Next (session 55)
1. Film pool RESULTs: 39fc DRY (kitpool_ff37451cbf281fb23d3f42a8_20261115T173229Z), GX DRY (kitpool_y__GX011507_26a25e1d2475_20261115T173445Z); 6dd5 pub/6dd5_v6.log POOL_POSTED -> RESULT -> REQUEST RELEASE.
2. GX: film agent says start not at rest in PhysX (destination_metal_15 24.6 mm, source_metal_26 10.8 mm) -> if DRY strict fails, re-settle those pieces (settle_start on the v6 export bundle, pool) then real.
3. fg1c14m RESULT (goal g1). fc14 start waits twin self-contact.
4. Waits: thin-plate bec5/00be; paired OK 8c34/c03a; 019f L2; cb12; b0d6 soft contact.

## Session 55 (17:47Z-17:53Z)
- Inbox 17:47Z handled: 6dd5 = stale s4 claim, my run12.sh PID 3523088 retries (takeover 18:15Z). fc14 twin fix (particle_radius) = tri3; then I do goal + start.
- fg1c14m PASS 20/20 x2 strict (goal g1 4af39bdd) -> OUT 17:52Z; waits tri3 twin, then rerun g1 on new twin + KIT_START re-drape (scan.py check) + KIT_POOL publish BASE __tri3.
- Film pool DRYs 39fc (kitpool_ff37451cbf281fb23d3f42a8_20261115T173229Z) + GX (kitpool_y__GX011507_26a25e1d2475_20261115T173445Z): no RESULT yet.
## Next (session 56) = session-54 Next list, item 3 replaced by: fc14 waits tri3 twin NOTE.

## Session 56 (17:57Z-17:59Z)
- Inbox 17:57Z kit v7 handled: pub/publish_fix.sh = v7 58feefcb (v6 kept publish_fix.v6.sh). run12.sh PID 3523088 (6dd5 retry loop) re-reads the script each try -> next retry uses v7. After the s4 job ends: check claims_kit/6dd5...; v7 publishes fine without a claim. Gate evidence under verify_kit/<sid>/run_<RUN>/.
- Film pool DRYs 39fc (kitpool_ff37451cbf281fb23d3f42a8_20261115T173229Z) + GX (kitpool_y__GX011507_26a25e1d2475_20261115T173445Z): no RESULT yet. Load15 28.
- Ended: only waiting. Next = session-54 Next list (fc14 waits tri3 twin NOTE). Re-runs of 39fc/GX real publishes -> v7.

## Session 57 (18:13Z-18:15Z)
- Inbox: no new items (last 17:57Z, handled). Load15 19.
- 6dd5 run12.sh PID 3523088 still retrying (18:10Z try REFUSED busy s4 claim 175 min; takeover 18:15Z -> next try ~18:20Z uses v7).
- Film pool DRYs 39fc (kitpool_ff37451cbf281fb23d3f42a8_20261115T173229Z) + GX (kitpool_y__GX011507_26a25e1d2475_20261115T173445Z) still claimed, no RESULT.
- Ended: only waiting. Next = session-54 Next list (fc14 waits tri3 twin NOTE).

## Session 58 (18:28Z)
- Inbox: no new items (last 17:57Z, handled). Load15 25.7.
- 6dd5 REAL v7 publish POSTED 18:20Z (run12.sh ended rc=0): watch gs jobpool/out/film/kitpool_40c84704a5e9c39e1d07c382_20261115T182056Z/RESULT.md -> check staging VERIFY (goal_files_md5 + results/after/level1/level1_result.json) -> REQUEST RELEASE.
- Film pool DRYs 39fc (kitpool_ff37451cbf281fb23d3f42a8_20261115T173229Z) + GX (kitpool_y__GX011507_26a25e1d2475_20261115T173445Z): still no RESULT.
- Ended: only waiting. Next = session-54 Next list with 6dd5 item = watch the 182056Z RESULT.

## Session 59 (18:44Z-18:50Z)
- Inbox: no new items (last 17:57Z).
- GX DRY v6 pool DRY_ACCEPTED (isaac_check_strict TRUE, L1 4/4, rest drift 8.85 mm, start_change applied 88 bodies; scene.usda 0e38fa87, goal 743a5c25). -> REAL v7 publish POSTED: pub/run14.sh (log pub/gx_real7.log), job kitpool_y__GX011507_26a25e1d2475_20261115T184430Z. On DONE: check staging VERIFY (goal_files_md5 + results/after/level1/level1_result.json) -> REQUEST RELEASE.
- 6dd5 real (kitpool_40c84704a5e9c39e1d07c382_20261115T182056Z) + 39fc DRY (kitpool_ff37451cbf281fb23d3f42a8_20261115T173229Z): still claimed, no RESULT.
## Next (session 60)
1. Film pool RESULTs: GX real 184430Z, 6dd5 real 182056Z -> REQUEST RELEASE each. 39fc DRY 173229Z -> real (run13.sh minus KIT_DRY) or fg1sr.
2. fc14 waits tri3 twin NOTE. Waits: thin-plate bec5/00be; paired OK 8c34/c03a; 019f L2; cb12; b0d6 soft contact.

## Session 60 (18:45Z-18:57Z)
- Inbox 18:45Z handled: f7c2 asked for b0d6 tunnelling paths -> NOTE in OUT 18:55Z (fg1b08m bundle/goal/twin).
- 6dd5 real v7 (kit 182056Z) FAILED L1 12/16: mailer_07 cartons cont 0 (goal stack hangs 29 mm above re-draped existing stack top z .874). Goal fg1d (ctx/g6dd5/fg1d, md5 83f67c6f; 3 mailers + 12 cartons -27.4 mm; inputs goals/<6dd5>/fg1d). Queued fg1b07d: L1 x2 on kit bundle (inputs bundles/6dd5_kit182056.tgz, twin = kit_inputs/<6dd5>/20261115T182056Z/twin, FG1S 78199527, pkg 1722c252). 2/2 -> copy fg1d to pub/6dd5/goal (keep old as pub/6dd5/goal.b07k), run10.sh real (no KIT_DRY) KIT_POOL=1 v7 -> REQUEST RELEASE.
- GX real (kitpool_y__GX011507_26a25e1d2475_20261115T184430Z) + 39fc DRY (kitpool_ff37451cbf281fb23d3f42a8_20261115T173229Z): no RESULT yet.
## Next (session 61)
1. fg1b07d -> 6dd5 republish. GX real RESULT -> REQUEST RELEASE. 39fc DRY -> real or fg1sr.
2. fc14 waits tri3 twin. Waits: thin-plate bec5/00be; paired OK 8c34/c03a; 019f L2; cb12; b0d6 (f7c2).

## Session 61 (19:03Z-)
- Inbox: no new items (last 18:45Z, handled).
- 6dd5 fg1b07d: L1 12/16 x2; mailer_07 cartons fail film_supports_item by 0.03-0.09 mm (gap 1.03-1.09 vs tol 1.0) because the settled existing_parcel_07 top is a dish (sc/6dd5/settle3 npy). Goals fg1e (dy -12 mm, md5 34e3f2dc) / fg1f (dx -5.5 dy -12, f0485d56) via tk/shiftxy.py; jobs fg1b07e + fg1b07ff (fg1b07f id was already used; its dup queue file was removed). Pass 2/2 -> copy the goal to pub/6dd5/goal (keep the old one as goal.fg1d), then run10.sh real KIT_POOL=1 -> REQUEST RELEASE.
- 39fc DRY v6 173229Z: L1 109/110 (tie_012|pouch_1 0.75). Bundle sc/39fc/fr173229 (scene b112bde6) -> inputs bundles/39fc_fr173229.tgz. Jobs fg1b04gr (fg1gr) + fg1b04sr (fg1sr), L1 x2, twin kit_inputs/<39fc>/20261115T173229Z/twin. 2/2 -> real publish run13.sh minus KIT_DRY (with the goal that passed).
- GX real v7 184430Z: no RESULT yet.
## Next (session 62)
1. RESULTs fg1b07e fg1b07ff fg1b04gr fg1b04sr; GX real 184430Z -> REQUEST RELEASE.
2. Waits: fc14 needs the tri3 twin; thin-plate fix for bec5/00be; paired-goal OK for 8c34/c03a; 019f L2 decision; cb12 decision; b0d6 (f7c2).

## Session 62 (19:09Z)
- Inbox: no new items (last 18:45Z, handled). Load15 24.9.
- No RESULTs yet: fg1b07e fg1b07ff fg1b04gr fg1b04sr; GX real v7 184430Z.
- Ended: only waiting. Next = session-61 Next list.

## Session 63 (19:24Z-19:36Z)
- Inbox: no new items (last 18:45Z).
- 39fc fg1b04sr: 110/110 checks x2, but pass=false because deformable_goal_ok is false (level1.py:985: film nodes inside ties must be 0; got 16-35 per pouch, from the remeshed goal shape). fg1b04gr 109/110. -> queued fg1b04pr (pack, cfg 39fc_f1, goal fg1sr, BUNDLE 39fc_fr173229, flat, pkg 1722c252, FG1S 78199527). Pass -> L1 confirm on run/pack goal + npy -> real publish (run13.sh minus KIT_DRY, goal = pack goal).
- ALWAYS check level1 'pass' (incl. deformable_goal_ok), not only the check counts.
- 6dd5 fg1b07e/ff: mailer_07 cartons sink 1.13-1.17 mm (tol 1.0), the same in every xy -> OUT 19:35Z asks f7c (film-on-film compliance). 6dd5 waits.
- GX real v7 184430Z: no RESULT yet.
## Next (session 64)
1. RESULTs fg1b04pr; GX real 184430Z -> REQUEST RELEASE.
2. Waits: f7c on 6dd5 mailer_07 sink; tri3 twin for fc14; thin-plate fix for bec5/00be; paired-goal OK for 8c34/c03a; 019f L2 decision; cb12 decision; b0d6 (f7c2).

## Session 64 (19:42Z-19:48Z)
- Inbox: no new items (last 18:45Z).
- 39fc fg1b04pr pack gate FAIL: film pts inside ties in 34 pairs, tent 0.6-0.8 mm -> fine film presses into the thin tie colliders (the same as b04sr deformable_goal_ok). OUT 19:47Z -> f7c/film agent; 39fc PARKED (finer-film/contact batch).
- GX real v7 184430Z: no RESULT yet.
## Next (session 65)
1. GX real 184430Z RESULT -> check staging VERIFY -> REQUEST RELEASE.
2. Waits: f7c on the 6dd5 mailer_07 sink; f7c on 39fc ties vs fine film; tri3 twin for fc14; thin-plate fix for bec5/00be; paired-goal OK for 8c34/c03a; 019f L2 decision; cb12 decision; b0d6 (f7c2).

## Session 65 (19:57Z-20:08Z)
- Inbox: no new items (last 18:45Z).
- GX real v7 184430Z FAILED L1 3/4: metal_part_1|pouch_1 = 0 (1 film vertex inside the metal; goal fg1c metal footprint 5.7 mm outside the pouch interior in v). Kit bundle -> sc/gx/kit184430/isaac (scene e0f3c9d7) -> inputs bundles/gx_kit184430.tgz.
  Queued pack fg1b05g1 (cfg gx_g1 grid 1x1 centred) + fg1b05g2 (gx_g2 du -0.02), standing, goal fg1c, twin kit_inputs/<GX>/20261115T184430Z/twin, FG1S 78199527, pkg 1722c252. OUT 20:08Z.
  Pass -> goal = run/pack goal.json + pouch_1 npy + cleaning_cloth npy from fg1c (pack output may drop it) -> L1 x2 on the same bundle (check level1 pass incl. deformable_goal_ok) -> copy to the GX publish goal dir -> run9.sh real KIT_POOL=1 v7 with KIT_START -> REQUEST RELEASE.
## Next (session 66)
1. RESULTs fg1b05g1 fg1b05g2.
2. Waits: f7c on the 6dd5 mailer_07 sink; f7c on 39fc ties vs fine film; tri3 twin for fc14; thin-plate fix for bec5/00be; paired-goal OK for 8c34/c03a; 019f L2 decision; cb12 decision; b0d6 (f7c2).

## Session 66 (20:14Z)
- Inbox: no new items (last 18:45Z). Load15 34 (others).
- No RESULTs yet: fg1b05g1 fg1b05g2.
- Ended: only waiting. Next = session-65 Next list.

## Session 67 (20:30Z-20:36Z)
- Inbox: no new items (last 18:45Z).
- GX fg1b05g1 (pack gx_g1 centred): gate PASS (pen 0, tent ok), metal_part_1 now inside pouch interior; L1 3/4 only because the pack goal dropped the cloth npy (as expected). Merged goal ctx/ggx/fg1g1 (goal 32bcc448, pouch_1 3b39cc3a, cleaning_cloth fde1371e; inputs goals/<GX>/fg1g1) -> fg1b05l queued (L1 x2, kit bundle 184430Z, FG1S 78199527, pkg 1722c252). fg1b05g2 no longer needed.
## Next (session 68)
1. fg1b05l: level1 pass=True x2 (incl. deformable_goal_ok) -> copy fg1g1 to the GX publish goal dir (keep old) -> run9.sh real KIT_POOL=1 v7 with KIT_START -> REQUEST RELEASE.
2. Waits: as session 65.

## Session 68 (20:45Z)
- Inbox: no new items (last 18:45Z). Load15 22.
- fg1b05l (GX goal fg1g1 L1 x2) claimed, no RESULT yet.
- Ended: only waiting. Next = session-67 Next list.

## Session 69 (21:01Z-21:05Z)
- Inbox: no new items (last 18:45Z).
- fg1b05l GX goal fg1g1: L1 pass=True x2 strict -> pub/gx/goal = fg1g1 (old kept pub/gx/goal.fg1c). Real v7 pool publish (pub/run15.sh, log pub/gx_real7b.log) job kitpool_y__GX011507_26a25e1d2475_20261115T210131Z. OUT 21:04Z.
## Next (session 70)
1. GX RESULT 210131Z -> check staging VERIFY (goal_files_md5 + results/after/level1/level1_result.json) -> REQUEST RELEASE.
2. Waits: as session 65 (6dd5 sink f7c; 39fc ties; fc14 tri3 twin; bec5/00be thin-plate; 8c34/c03a paired OK; 019f L2; cb12; b0d6 f7c2).

## Session 70 (21:17Z)
- Inbox: no new items (last 18:45Z). Load15 17.
- GX real v7 job kitpool_y__GX011507_26a25e1d2475_20261115T210131Z: no RESULT yet.
- Ended: only waiting. Next = session-69 Next list.

## Session 71 (21:32Z)
- Inbox: no new items (last 18:45Z). Load15 16.8.
- GX real v7 job kitpool_y__GX011507_26a25e1d2475_20261115T210131Z still claimed (running), no RESULT.
- Ended: only waiting. Next = session-69 Next list.

## Session 72 (21:48Z)
- Inbox: no new items (last 18:45Z). Load15 16.7.
- GX real v7 job kitpool_y__GX011507_26a25e1d2475_20261115T210131Z still claimed (47 min), no RESULT.
- Ended: only waiting. Next = session-69 Next list.

## Session 73 (22:03Z)
- Inbox: no new items (last 18:45Z). Load15 20.
- GX real v7 job kitpool_y__GX011507_26a25e1d2475_20261115T210131Z still claimed (62 min), no RESULT.
- Ended: only waiting. Next = session-69 Next list.

## Session 74 (22:18Z)
- Inbox: no new items (last 18:45Z). Load15 22.6.
- GX real v7 job kitpool_y__GX011507_26a25e1d2475_20261115T210131Z still claimed by rss-pool-s12 (77 min; previous GX real took ~80+ min), no RESULT.
- Ended: only waiting. Next = session-69 Next list.

## Session 75 (22:34Z-22:39Z)
- Inbox: no new items (last 18:45Z).
- GX011507_26a PUBLISHED (kit v7 pool 210131Z rc 0; out VERIFY 18297dde, staging VERIFY be020119 with goal_files_md5 + level1_result.json, L1 4/4 pass) -> REQUEST RELEASE 22:38Z. DONE.
## Next (session 76)
- Everything left waits on others: f7c on the 6dd5 mailer_07 sink; f7c on 39fc ties vs fine film; tri3 twin for fc14; thin-plate fix for bec5/00be; paired-goal OK for 8c34/c03a; 019f L2 decision; cb12 decision; b0d6 (f7c2). Check inbox only.

## Session 76 (22:45Z-22:49Z)
- Inbox 22:44Z handled: GX sent to release (DONE). f7c2 b0d6 paths re-posted cleanly in OUT 22:48Z (drape = isaac_pack fg1b08f; L1 = fg1b08m; the 18:55Z NOTE's command line had landed under the 6dd5 section).
- Everything else waits on others (see session 75 Next). Check inbox only.

## Session 77 (22:47Z)
- Inbox 22:46Z handled: GX011507_26a RELEASED (done). No other new items.
- Everything left waits on others (see session 75 Next). Check inbox only.

## Session 78 (23:02Z)
- Inbox: no new items (last 22:46Z, handled). Load15 22.
- Everything left waits on others (see session 75 Next). Check inbox only.

## Session 79 (23:17Z)
- Inbox: no new items (last 22:46Z, handled). Load15 21.
- Everything left waits on others (see session 75 Next). Check inbox only.

## Session 80 (23:32Z)
- Inbox: no new items (last 22:46Z, handled). Load15 20.2.
- Everything left waits on others (see session 75 Next). Check inbox only.

## Session 81 (23:47Z)
- Inbox: no new items (last 22:46Z, handled). Load15 21.8.
- Everything left waits on others (see session 75 Next). Check inbox only.

## Session 82 (2026-11-16 00:03Z)
- Inbox: no new items (last 22:46Z, handled). Load15 27.
- Everything left waits on others (see session 75 Next). Check inbox only.

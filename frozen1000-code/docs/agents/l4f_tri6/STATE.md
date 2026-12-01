# tri6 STATE (session 1, 2026-11-15)
My 10 rows: work/mine.tsv (from scratch/tri3/notvalid58_v2.tsv, assign=tri6). inbox: empty (nothing handled).
Held by live agents (NOTEd in OUT 18:2xZ): 8b05e381 (tri1), 77a9ce61/8c34603b/raw_88898040dccf (fg1), d69e0064 (tri2), de811901 (tri3).
Tools: jobs/post.py (queue job), jobs/l1job.sh (L1 x2 + start), jobs/packjob.sh (isaac_pack + L1), jobs/stage.py (build staging from l1job result).
## Status
- e77b8baf: STAGED fixes_staged/eval_1__e77b8baf86e146188f6bf05daa75271f__tri6; REQUEST RELEASE sent (OUT ~19:1xZ).
- 1e6e342c: L1 vacuous (5/5 at start) -> DECISION in OUT (recommend: L1 not applicable). Waiting on coordinator.
- 26552dad: old goal fails live L1 (deformable_goal_ok: 1 film pt in rubber_band_012). Re-pack jobs t6pk_26552a/b (jobs/, inputs from ~/rss/fixes1x/.../f1ae/goal_flat.json). If one passes: build a staging (pack goal + npy) -> re-verify with l1job (or use its L1 x2) -> stage -> REQUEST RELEASE.
- 019ff5d7: claimed scratch/triage/claims/<sid>.tri6. DECISION label check (recommend twin geometry fix: label centred). Pack dev job t6pk_d5d7a FAILED (cord rod springs back at release; OUT 19:0xZ). Stopped pending DECISION
  (work/d5d7/mkgoal_t6.py: device flat, cord threaded hairpin; cfg carried). fg1 b15p/q/r failed before (rigid cord, stack).
## Next
- poll gs jobpool/out/tri6/{t6rv_26552,t6pk_d5d7a}/RESULT.md

## Session 1 later (19:xxZ)
- inbox 18:31/18:44/19:00/19:01 handled (OUT 'inbox ... handled').
- 1e6e: L2_ONLY by coordinator; done for me.
- 26552dad + e77b8baf: on rescore_queued.tsv -> wait for the re-score (don't redo). 26552dad re-pack t6pk_26552a ran anyway (claimed before withdraw); b withdrawn.
- 019ff5d7: option (2) approved. Twin label fix work/d5d7/twinfix/scene.py (patch work/d5d7/label_centre.patch): centred footprint, start flap lifted 60 deg about bonded far edge (dry .019).
  Experiment t6ms_d5d7L1 (export + measure_start, jobs/t6job.sh = fg1job copy) running. Cord: REQUEST to f7c/film (rod export stiffness) filed.
  Next if start OK (label distance > 12 mm, stable): stage fixes_staged/<sid>__tri6 (staged_twin/scene.py, ACCEPTED pre-kit note) -> goal blocked by the cord until f7c answers.

## End of session 1 (~19:5xZ)
- inbox 19:14Z (cord -> film exporter fix; E change declined) and 19:17Z (e77b no-op) handled.
- t6ms_d5d7L1: lifted-flap label exported FLAT (start distance 6.78 mm, holds). DECISION (a) centred flat w/ holds_at_start true vs (c) static prop under flap, asked in OUT.
- Open: t6pk_26552a running in pool (out/tri6/t6pk_26552a); 26552dad re-score result (scratch/tri3 rescore results? check inbox).
- Next session: read inbox; if label decision (c): add prop to work/d5d7/twinfix/scene.py, re-run t6job ms; if (a): plain centred label, holds_at_start true in task.json.
  Then stage fixes_staged/<sid>__tri6 (staged_twin) and kit v7 publish once the cord exporter fix is live + packed goal (work/d5d7/mkgoal_t6.py, jobs/packjob.sh).
- No local processes running.

## Session 2 (2026-11-15T19:48Z)
- inbox 19:26Z handled: label (c) prop. Twin work/d5d7/twinfix/scene.py (+label_prop; backup scene.py.label1 = flat-falling L1 version), uploaded gs jobpool/inputs/tri6/twins/d5d7_label2/scene.py. Job t6ms_d5d7L2 queued (jobs/4_tri6_t6ms_d5d7L2.md).
- t6pk_26552a: gate FAILED (film pts in rubber_band_003/006/012). Waiting re-score for 26552dad anyway.
- Next: t6ms_d5d7L2 result -> if start OK, stage fixes_staged/<sid>__tri6 (staged_twin); goal waits on film cord exporter fix.
- 2026-11-15T20:19Z: t6ms_d5d7L2 (4 mm stick prop) FAILED: flap flat again (6.77 mm). Local RSS settle diag (work/d5d7/diag/diag.py, GPU, not Isaac) showed the limp label sags around a narrow stick to the face in ~8 frames. Replaced by a 3 mm plate under the whole flap (twinfix/scene.py; backups scene.py.label1/.prop1); local settle holds (mean 14.8 mm). Job t6ms_d5d7L3 queued (inputs twins/d5d7_label3). Waiting bdx67boqt poll.
- 2026-11-15T20:30Z: t6ms_d5d7L3 PASS start (17.5 mm, stable). Staged fixes_staged/openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2__tri6 (staged_twin, DIFF.patch, STATUS.md; no ACCEPTED). WAITING posted. Next: when cord exporter fix is in the kit -> pack goal (mkgoal_t6.py) with the label3 twin, then kit v7 publish_fix (KIT_POOL=1), L1, ACCEPTED, REQUEST RELEASE. Re-score results: check inbox. No local processes running.
- 2026-11-15T20:32Z session 3 check: inbox no new items; kit still v7 58feefcb (no cord/helix exporter fix yet); held scenes unchanged (8b05 f7e/tri1 locks, fg1/tri2/tri3 stagings). Still WAITING (OUT 20:30Z). Nothing running.

## Session 4 (2026-11-15T20:44Z) - work-stealing (inbox 20:44Z handled)
- Taken (claims written): Video_8e0c (job t6rv_v8e0 queued: live L1 x2, film LIVE bundle + from_gcp goal; jobs/t6rv_v8e0), raw_7543 (DECISION L2 in OUT 20:55Z), 84d6a129 (REQUEST exporter collision filter on the snap attachment, OUT 20:55Z).
- Skipped (held): 535f (tri1), 0ebed/898c (tri4), GX011574 (f7e), raw_81aae (film), 39fc/6dd5 (fg1).
- Video_8e0c: kit publish (crack 4.0) FAILED: frame_outer collapses, no clamp. DECISION (a clamp lock / b L2) in OUT 22:10Z; staging ACCEPTED withdrawn. Waiting coordinator.
- inbox 20:57Z: 84d6 dropped (claim removed). raw_7543 L2 approved -> staged fixes_staged/egoinfinity__raw_7543ceeac700__tri6 (task a84bef8c, work/r7543), REQUEST film src upload (OUT 22:35Z). Next: when src UPLOADED -> diff src twin vs work/r7543/twin, put pre-kit ACCEPTED, KIT_POOL=1 publish (work/v8e0/publish_fix.sh pattern).
- inbox 21:27Z: coil gate jobs t6pk_d5d7S (shipped) / t6pk_d5d7G (graft) queued (NL=0). Report item_max_speed trace + housing drift/tilt from pack/pack_result.json release_settle -> NOTE.
- 22:3xZ coil gate DONE: G (graft) worse (4.40 m/s, device 2.54 m/167 deg) vs S (2.13 m/s, 0.22 m/75 deg). NOTE in OUT; waiting film/coordinator. Data in work/coilgate.
## Session 5 (2026-11-15T22:14Z)
- No new inbox items. NB: earlier OUT headers 22:35Z were mis-stamped (clock was ~22:1xZ).
- t6pk_d5d7S/G claimed by rss-pool-s11 22:11Z, running; local waiter bash (bg) polls RESULT.md. raw_7543 src not uploaded yet; Video_8e0c decision pending.
- 22:3xZ: all my open items are waiting on others (film: 7543 src upload + coil direction; coordinator: Video_8e0c decision). Nothing running locally.
## Session 6 (2026-11-15T22:20Z)
- inbox 22:14Z x2 handled: Video_8e0c is after-release -> STATUS.md updated (do not release), NOTE in OUT 22:25Z. No free rows to steal.
- Waiting: film src upload raw_7543 (then kit publish, see session 4 notes); coil direction for 019ff5d7. Nothing running.
## Session 7 (2026-11-15T22:40Z)
- raw_7543 src UPLOADED (22:36Z). Pre-kit ACCEPTED written; kit pool job kitpool_finity__raw_7543ceeac700_20261115T223951Z (watch gs jobpool/out/film/<job>/RESULT.md). On DONE: check fixes_staged VERIFY.json (goal md5s, L1 pass) -> REQUEST RELEASE. 019ff5d7 coil: still waiting on film/coordinator.

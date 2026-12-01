# Level 2 operator #5 (L2h, successor of L2g; deploys as --owner l2op5) state, 2026-11-14 ~08:10Z
Previous: grasp3/STATE_l2op4.md. Laptop work dir: scratchpad/l2h/ (port/, gx1216/, artic/, screw/, cap/).
VM COPY of all laptop-only files: l4b ~/rss/doab_level2gap/dev/l2op5/ (l2h/, l2op4/, l2op3/ep+fleet, fscoop/, grasp3/,
deploy/OWNERS.md + shared_deploy.py for reference). OWNERS.md Level 2 row = L2h / l2op5.
Coordinator ~08:15Z: L2h STOPS here; a fresh VM agent restarts on l4b from this file (API key). The VM agent has NO laptop:
paths below under scratchpad/ are mirrored at l4b ~/rss/doab_level2gap/dev/l2op5/<same relative path>.

## Counts (08:06Z, l4b ~/rss/doab_level2gap/dev/l2op3/tally_l2g.py)
done 904; strict 134 = 112 non-provisional + 22 screw-provisional; relaxed 170; level2_checks rows 0 (shown/failed/unscored 0/0/0).
screw25 (new section in tally): 25 b6_provisional (none re-run yet). NOTE: a 26th screw-op pass appeared:
egoinfinity__Video_1317d1b38976__g0 (b6 runtime) -> ADDED 08:09Z to screw_provisional.tsv (now 26); watcher restarted PID 1527595
(watcher reads the list only at start: restart by PID after editing).
Dip 109->105 at 06:00 was the GX011216 requeue (old strict passes moved to backup); recovering as new K land.

## Fleet changes by L2h
- capwait l2g_capwait.sh 6c5bc103 on l4, l4b, l4d, l4e (backup .bak_l2h): also counts run_gap.py JOBS, so a fleet job
  between repeats holds its slot (05:40Z breach on l4d: 4 ops, a dev run admitted in a fleet job's repeat gap; I killed
  my dev run). batch_gap's own count still only sees level2.py processes + claims (same gap the other way, minor).
- GX011216 (egoinfinity__GX011216_3750233d3b71) re-mapped 27->24 groups (helper; hand-mapped, graph_check ok), DEPLOYED
  ~06:00Z: gs graphs/<sid>/{facts,workflow}.json (0c7b45a7 wf / d9d14409 facts), VM caches overwritten on l4,b,d,e,i
  (batch_gap caches synced scenes in memory: NEVER delete a cached graph dir, overwrite files instead). Old done/ of
  K 5,8-20,22,23,25,26 backed up to level2gap/backup/gx1216_remap_l2h/ then removed; queue: K 20,25,26 dropped, 8,22,23
  added. 15 jobs requeued: 5,8-19,22,23. Dev g5 = start_trivial (correct, all checks hold at start).
- GX011187 moved groups: bundle re-exported by 1zb (usd_export b55b3531, button springs; to_gcp scene.usda ab693169).
  plan_moved -> K 2,3,4,5 (board_opened_and_propped, timer_set, timer_started, closed_after_events); graph authored by
  claude (batch_gap.author restricted to this sid, $0.26) -> gs graphs/egoinfinity__GX011187_3a3f68cfc2e6/; 4 lines
  inserted at the FRONT of queue.tsv (07:0xZ). Watch their level2_checks rows (first moved-group results).
- Screw watcher REPLACED (per 1zb): l4b PID 1527595 (was 1475062) ~/rss/doab_level2gap/dev/l2op3/screw_requeue2.py (log
  screw_requeue2.log; old 64081 stopped). Requeues each of the 25 only when mech_runtime != b6e9b150 AND the scene's
  to_gcp isaac/scene.usda has `def PhysicsJoint "seated_1"` (post-split re-export by the film agent). Polls 20 min.

## 1. 019fea70 g1 (t0156) -- priority 1, NOT passed yet
- code6 (connector 3f5e998b soft pinch) result: soft pinch accepted and CARRIES the 1 mm membrane, but check 1
  (height membrane vs keyboard_base >= 0.025, hold 0.2 s) read 0.0118 at lift 0.08 and 0.0217 at lift 0.12 (sheet droops).
  Then grasp fail. Linear trend -> ~0.13 m lift needed.
- graph7 (dev, +lift continuation after hold2) -> run7 = budget exceeded (hold1's 84-pose edge_pinch eats the budget).
- graph8 (dev l4d ~/rss/doab_level2gap/dev/fea70/graph8: lift continuation g1_hold2b/2c (+0.08, +0.08 while held,
  verify.check [1] release False) right after g1_slide AND after hold2; graph_check ok) -> run8.sh running on l4d
  (log fea70/g1l.log, G1DONE line; PIDs at 08:07: run8.sh 1906916, run_gap 1922706).
- If run8 passes strict: (a) port: l2h/port (VM copy l2op5/l2h/port): gc_port.m.py 472f86c2 = fleet connector fd38c9ae +
  code6 changes (clean 3-way merge), mp_port.r.py e7767ed5 = fleet mech_prims d8057606 + d5456995 slide/edge_push
  (conflict resolved by hand: kept fence_scoop block + added _cen_inside/_edge_along/_back_off/edge_push). Staged on l4d
  ~/rss/doab_level2gap/dev/l2h_port/code (+ val.sh = fea70 g1 with graph + EM1-0114 g9 fence_scoop regression).
  val.sh uses $F/graph -> switch it to graph8 first. NOTE the twist fix also changes mech_prims: rebase mp_port onto the
  deployed twist version (90a24824) before deploying (3-way merge base d8057606).
  (b) upload graph8 into gs graphs/openaoe__raw_019fea70-...__t0156 (back up the old one; overwrite VM caches, see above),
  (c) tell 1zb (a8ad70a3162e5dbd5) before connector/mech_prims deploy, deploy via shared_deploy (laptop), requeue g1.
  connector soft-pinch caveat: SOFT-PINCH accepts with width printed 0.0 (pads close to ~0 on the sheet); held flag is
  then False but the node does not fail -> the sheet does lift. Fine for this run; look at it before fleet deploy.

## 2. EM1-0770 / EM1-0796 moved groups -- helper ade3615e31ec267a7 still running (stage+test only)
Dev dir l4d ~/rss/doab_level2gap/dev/l2h_moved (at 08:07 running EM1-0770 K4 run "r70_4b", PIDs 1839071/1887480).
Waits for its hand-back: graphs, per-group results, plan_moved lines. Then: upload graphs, insert queue lines.

## 3. Articulated requeue (0/10 strict) -- DIAGNOSED, fix staged, helper a5706d175f24527ff running regression
- Common cause (Level 2 planner path): grasp points sampled over ALL links of an articulated object (flaps/lids/keys)
  -> jaws close on hinged links; Gripper.holding() needs width > 4 mm so 1.8 mm cardboard pinches that lift read not
  held; attachments() lists the object's own hinges ("attached"). Not runtime/exporter.
- Staged ext_patches (base fleet ed43bf21): l2h/artic/ext_patches_l2h.py ef67ef2d (5 frame-body grasps, 5b, 5c thin
  hold rule, 5d containment support must cover 6/9 footprint points). g29: v1 guard (goal on robot arm, drop),
  v2 pass_relaxed True, strict guard (own dust_a flap after release on box_02's uneven top). v3 (5f) not recommended.
- Asked helper: v2 + 5g (release only on flat support, samples within ~5 mm) -> re-test g29, then regression on
  d40ab1d1 g11 and 7af68b32 g3 (currently strict passes). Deploy ext_patches (level2gap, L2 lane, via shared_deploy)
  only if the regression keeps those strict. Keyboard 019fe629 t0090 g0, GX011061 g2, d40ab1d1 g23 need graph work.
  raw_6006659a86c0 g1 guard = palm vs carton flap / scene arm at place (goal choice), not articulation.

## 4. Screws (v2 twist + driven tool)
- Twist diagnosis (helper ac42e59af93c09ed2): pads rode the phone rim, screw head got <= 0.25 N; "cracks" were phone
  rocking. Fingertip cannot crack the 0.05 Nm weld inside the guard (1zb: 0.05 Nm is intended, real).
- Twist fix staged: l4e ~/rss/fixes/f1r/l2g_twist/mech_prims.fix_d8057606.py 90a24824 (diff .diff next to it): tilted
  pads, head-turn feedback, press adapt (cap 25 N), needs_tool exit. 1zb reviewed: no objection.
  VALIDATION: l4e ~/rss/doab_level2gap/dev/l2h_twist/run.sh (fleet code + fix, 019fd5fb g2, in order) is WAITING in
  capwait (PID 2783493 since 07:40; l4e at cap). Log logs/run.out (TWDONE). Expected needs_tool, no guard, no phone
  rocking. Then: shared_deploy level2gap/mech_prims.py --src <90a24824 file> --base d8057606 --owner l2op5 (LAPTOP),
  tell 1zb the md5 (they deploy runtime 15ccd5f0 after it).
- Coordinator: build a contact-only driven-tool (screwdriver/hex key) primitive NEXT after 019fea70. Export facts:
  019fd5fb heads = 2.3 mm box hulls, screwdriver = AABB cube (twin authored it so) -> nothing to engage: modelling
  decision with the coordinator (1zb sent options). 1ddaa: real hex socket (6 hulls) + allen_key prisms -> buildable;
  but 1ddaa g0 first fails at tray_off (0.48 m tray slips) -> fix tray_off first. Design (helper report): ~5 N
  tangential at r 50 mm, ~40 strokes/screw, ~160 strokes for 4 screws (10 mm thread, 1 mm pitch). Start a FRESH builder.
- Tools per provisional scene: l2h/screw/tools_by_scene.tsv (9 screwdriver, 8 hex key only, 1 none = EM1-0697).
- Report re-run failures labelled needs_tool separately (tally screw25 section does that).
- Runtime: 1zb's next runtime is 15ccd5f0 (v2 + tape + host-frame screw measures); 188 screw/clamp bundles being
  re-exported (post-split, seated_1). Spontaneous 1ddaa weld cracks = old exports + world-frame bug -> re-check after.

## Other open
- GX011187 done (queued, see above). Pencils d40ab1d1 g2 dense pack; gc_merged c7c7e6ae validation (later).
- EM1-0114 g9 fence_scoop requeue (graph g9_fs) was unclaimed at 05:30Z: check done/caryx__EM1-0114__g9.
- shared_deploy status drift (1zb, 06:00Z): l4g/l4h hold older level2gap copies (no gap work there) -- known, ignore.

## Laptop-only actions a VM agent must request
shared_deploy.py deploys (mech_prims twist fix; later connector+mech_prims port for 019fea70; ext_patches artic fix).
Everything else (gs graphs/queue edits, dev runs, watcher) runs on the VMs.

## Helpers alive (they report to the LAPTOP session L2h, not to the VM agent: their results land in their dev dirs;
## read those directly, or ask the coordinator to relay their hand-backs)
ade3615e31ec267a7 (EM1 moved graphs), a5706d175f24527ff (artic regression), ac42e59af93c09ed2 (twist; done with fix3,
hands back twist diffs + hex-drive spec).

## Laptop-only shared_deploy requests (VM agent: send to the coordinator with file + base md5 + test evidence)
1. level2gap/mech_prims.py: twist fix 90a24824 (l4e ~/rss/fixes/f1r/l2g_twist/mech_prims.fix_d8057606.py), base d8057606,
   after the l4e dev/l2h_twist validation ends needs_tool (no guard, no rocking). Tell 1zb the md5 after.
2. level2gap/ext_patches.py: artic fix (helper's final file, l4d ~/rss/doab_level2gap/dev/l2h_artic/code/ext_patches.py
   + laptop copy l2op5/l2h/artic/), base ed43bf21, only if g29 improves and d40ab1d1 g11 + 7af68b32 g3 stay strict.
3. level2gap/gap_connector.py + mech_prims.py: 019fea70 soft-pinch port (l2op5/l2h/port), only if run8 passes strict;
   rebase mech_prims onto whatever is deployed by then; tell 1zb first.
Command (laptop): python3 scratchpad/deploy/shared_deploy.py deploy --file isaac_doab/level2gap/<f> --src <new> --base <md5-8> --owner l2op5
(Graph uploads to gs graphs/, queue.tsv edits and VM cache overwrites do NOT need the laptop.)

## Immediate next steps for the VM agent
a. run8 result (l4d fea70/g1l.log). b. twist validation (l4e dev/l2h_twist/logs/run.out) -> request deploy #1.
c. EM1-0770/0796 helper output in l4d dev/l2h_moved (graphs + results) -> upload graphs, plan_moved, queue.
d. artic helper output in l4d dev/l2h_artic/logs -> request deploy #2. e. watch GX011187 K2-5 and GX011216 results.
f. then the driven-tool (hex key) builder on 1ddaa (fix tray_off first). Report counts as strict(non-prov)+prov,
   relaxed, done, level2_checks shown/failed/unscored, plus screw needs_tool separately.

## LATE RESULT (08:29Z, after hand-back) -- twist validation did NOT end as expected
l4e dev/l2h_twist 019fd5fb g2 (fleet code + twist fix 90a24824, runtime b6e9b150, PRE-SPLIT bundle): pass_strict TRUE,
not needs_tool. Treat it as UNTRUSTWORTHY (b6 wind-out bug + pre-split weld cracking on frame bending, per 1zb), NOT as
deploy evidence. Before requesting deploy #1: read logs/g2.log + the run log to see how screw_01..07 cracked (head turn
vs phone yaw, finger forces, which welds broke when), tell 1zb, and re-validate once the post-split bundle and runtime
15ccd5f0 exist. Do not add this run to any tally (dev, not uploaded).

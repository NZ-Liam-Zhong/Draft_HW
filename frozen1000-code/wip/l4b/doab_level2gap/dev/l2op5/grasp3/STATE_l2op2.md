# Level 2 operator (OWNERS: "Level 2 agent abbcda84c5377e4b5") state, 2026-11-14 ~00:10Z

## Fleet
- Level 2 VMs now: l4, l4b, l4d, l4e. l4f + l4j given to fixes (marker ~/rss/doab_level2gap/NO_GAP_FIXER_RESERVED,
  workers stopped, running ops left to finish). l4i reserved (suite). batch_gap does NOT read markers: convention only.
- mech_runtime owner is now fixer 1z (aa8a0168c24cefe1f), not 1r.

## Done
- level2.py 7e9efb06 deployed fleet-wide (artic-root pose fix). 10 articulated lift-0 ops requeued (l4d dev/rq/ids.txt).
- l4e orphans (fixer 1r pkill) killed; Video_fe08 g9 + ae9b57 g2 claims cleared (requeued). My sweep also killed one
  of 1r's runs (told them). 7af68b32 g3/g6/g9 go with the region requeue.
- Fix queue: 7af68b32 l2-goal-region-unsupported row (stale) + superseding l2-planner-bug row appended.

## Planner region-frame fix: DEPLOYED 2026-11-14T00:14Z (planner_lib 23ca8515; l4h/l4k have no planner_lib) + 23 ops requeued (l4d dev/rq2), l4f dev harness removed
- grasp3/region/planner_lib.py 23ca8515 (base fleet 100d8d53): derive_goal containment uses doab_eval region_frame
  (spots in region frame, rotated inside check, lo/hi = rotated-region world AABB so ext_patches 2b/2c still work).
- Validated on l4f dev/region (LEVEL2GAP_L2=~/rss/isaac_doab/level2_dev_region): 7af68b32 g3 PASS strict (was fail);
  d40ab1d1 g14, 6960ec24 g0, 16a5a5c9 g2 hold strict.
- Deploy: python3 scratchpad/deploy/shared_deploy.py deploy --file isaac_doab/level2/planner_lib.py --src scratchpad/grasp3/region/planner_lib.py --base 100d8d53 --owner abbcda84c5377e4b5
- Then requeue: scp grasp3/region/requeue.sh + requeue_region.txt (23 ops) to a Level-2 VM, run `bash requeue.sh requeue_region.txt`.
- Then delete l4f ~/rss/isaac_doab/level2_dev_region and dev/region.

## 019fea70 g1 (diagnosed)
- slide_to_edge pushed the membrane over the table's y- edge, but /root/Static/robot_mount continues that surface at
  the same height -> no pad room; all 42 pinch poses hit table/mount (diag: l4d dev/fea70/dpinch_a.log).
- Fix: grasp3/mech_prims.py b24b6673: slide_to_edge only picks a FREE edge (probe 2-35 mm below top past the edge).
  Running since 23:45Z (~50 min wall): l4d dev/fea70/run2.sh -> g1e.log (G1DONE line at end; twin log level2gap_run5.log) (code2 = connector 9a492907 + mech_prims b24b6673).
- If strict pass: stage4/reg.sh (update stage4/code to the new files first), deploy mech_prims + connector, run_g0.sh,
  tell fixer 1r/coordinator so 019fea70 can be ACCEPTED.

## Grasp work (not deployed)
- edge_push (EM1-0114 g9): v2 in mech_prims b24b6673 (ov<=0.2 L, half-speed creep near edge, hold 0.3 s, back-off,
  fell-off check). v1 overshot (24 mm, fell); centroid guard stopped at 3 mm (point centroid skewed) -> removed;
  last run (ep6) stalls with far side ~6 mm short of the edge ("part does not move"): stall detector or tips catching.
  Next: log per-step trace; relax stall test near the edge (tiny creep steps make fol<0.3d noisy).
- Connector merge for deploy: grasp3/gc_merged.py c7c7e6ae = 9a492907 + grasp fallback + edge_push wrapper.
- Pencils d40ab1d1 g2: root cause = top-grasp fingertip floor zbot+20 mm puts tips at a 5 mm pencil's top (pads close
  above the equator -> squeeze out). ext_patches 03df2dec (grasp3/pencil) adds tips 2-3.5 mm above support for parts
  < 12 mm; regressions 6960ec24 g0 + 6bb379f0 g0 hold; but in the dense pencil pack all 932 grasps collide with
  neighbours (no_grasp). Needs neighbour clearing (clear_blockers in gc_merged) or an axial push-out primitive.
- part_01 7af68b32: was the planner region bug (fixed above), not unsupported region.

## Release K note (evaluator a61367a9b91a95434)
- Unread arg keys now Unmeasurable; event/history keys deferred to Level 2 (fix queue family ignored-task-args,
  "history/event -> Level 2"). Not yet handled.

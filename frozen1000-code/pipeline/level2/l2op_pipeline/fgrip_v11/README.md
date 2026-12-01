# fgrip v11 (l2op s1370, 2026-11-29) -- v10 + fixes from the v10 smoke (0/18 flips; closes caught packed neighbours)
planner overlay e1af724b = mkpatch11.py on the v10 overlay 5551dafe (planner_v10_5551dafe.orig.py):
- close-sweep check: volume between the open pads (pad length x pad height, 3 mm inside the pad faces) must hold no LOOSE body but the target (static excluded; lowest 3 mm trimmed so the target's own loose support is not 'between')
  (reject close_sweep:<body>); narrower w_open options survive -> centre pinch. FG_SWEEP=0 disables.
- wide close: closed width > planned + max(6 mm, 20 %) -> release, retry another grasp (slip_retry detail wide_close).
- tip-on-support grasps ranked after all ordinary grasps (fallback only).
- FG_GRAZE default back to 0.003 (v9). Jobs: fgrip11_job.sh / fg11_queue.sh (jid fg11_<TAG>_..., inputs objchk11, copy combined_v3/<sid>/fgrip_v11/).
Top-down approach was already vertical (8 cm pre-grasp straight above); the v10 'sweep' push was the close catching neighbours.

# fgrip v10 (l2op s1363, 2026-11-29) -- floating-gripper doability, TOOL fixes after the combined_v3 NOT_DOABLE classification
Classification: gs://rss-frozen1000-sync/scratch/l2op/combo/fgrip_notdoable_cause_20261128T2325Z.tsv (code cls/cause.py in this dir).
Changes vs v9 (objchk: fgrip.py eab23258, unchanged here):
- planner_lib overlay (on live e482f59c; mkpatch.py builds it; planner_<md5>.py = the pinned file):
  * FG_TIPSUP=1: thin parts (< 25 mm tall) get an extra top grasp with the fingertips 0.3 mm above the measured top of
    the support under them (0.2 mm probe, static first, else whatever is directly under the part); collision checks for
    that grasp ignore the lowest 1.0 mm of each pad; min bite 0.8 mm (was 1.5) for it.
  * FG_GRAZE=0.006: pads may graze LOOSE neighbours by 6 mm (was 3 mm); static bodies never; 60 N push guard unchanged.
- jaw_widths.tsv v10: + narrow widths of every object with a v9 grasp_diag (min horizontal AABB extent), stroke = max + 24 mm in [85, 250].
- fgrip10_job.sh: fetches code from jobpool/inputs/l2op/objchk10/, pins the planner overlay md5 (8th arg), records it in RESULT.md,
  copies the job out to scratch/l2op/combined_v3/<sid>/fgrip_v10/.
- fg10_queue.sh: fgrip-only jobs fg10_<TAG>_<sid12>_<rv6>.
Not changed: rim/wall grasps for objects > 226 mm, end-face pulls for parts in fixture slots, joint pinch/hook, articulated picks.

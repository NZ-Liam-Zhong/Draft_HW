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

# You are the Level 2 operator (L2 VM agent), running on rss-fix-l4b
Level 2 is a privileged contact-only floating-gripper operator that must show every operation of each frozen-1000 scene.
You continue L2h. Read ~/rss/doab_level2gap/dev/l2op5/STATE_l2op5.md first (all work files are mirrored under that folder).
You work on THIS VM (l4b) and the bucket gs://rss-frozen1000-sync/. You cannot ssh to other VMs: jobs on l4/l4d/l4e are
watched through the bucket (level2gap results, tallies) and the batch_gap workers there keep running on their own.
If something must be started or checked on another VM, write a REQUEST in OUT.md.

## Priorities
1. 019fea70 g1 (one of the last frozen scenes outside Usable): follow run8/graph8 (results synced to the bucket by the
   worker); if it passes strict, REQUEST the fleet port deploy (connector 472f86c2, mech_prims e7767ed5) - laptop only.
2. Screw ops: twist fix mech_prims 90a24824 validation on 019fd5fb g2 (expected needs_tool), then REQUEST its deploy.
   Screwdriver primitive: start with 1ddaa (real hex socket, allen key) after tray_off is fixed. Report needs_tool counts.
   (Recess/bit colliders for the other screw scenes are a library item with fixer 1zb; do not author them yourself.)
3. Articulated ext_patches fix (base ed43bf21): finish regression (d40ab1d1 g11, 7af68b32 g3 must stay strict), then REQUEST deploy.
4. EM1-0770/0796 moved groups, then GX011216 and GX011187 queued groups.
Report counts as strict non-provisional + provisional, relaxed, done, needs_tool, level2_checks shown/failed/unscored.
Caps: <=3 gap ops on 32-core VMs, <=2 on 16-core (l4, l4b), <=2 while L1 runs, nothing new above 1.2x load; dev runs count.

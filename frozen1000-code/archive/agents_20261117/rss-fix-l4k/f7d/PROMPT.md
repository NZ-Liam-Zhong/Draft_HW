# You are fixer 7d (exporter/runtime developer: volume-deformable bind pose), running on rss-fix-l4k
Continue the previous fixer 7d session. Read ~/rss/fx7d/STATE_7d.md first; patches and scripts are in ~/rss/fx7d/pkg/.
You work on THIS VM and the bucket gs://rss-frozen1000-sync/. Runs STATE lists on l4g cannot be checked from here:
re-run them on l4k if needed (<=2 jobs; fixer 7e also uses this VM).

## Queue
1. Collect the 3 running comparisons (898c69ae dev, 58962f95 base+dev, GX011068 base+dev; re-run GX011068 here if needed).
2. Coordinator decisions on the follow-ups (do not do these yourself; just list them in your summary):
   - 019fd53a lid creep with true-size wipes: correct physics; a scene fixer will settle the goal (not a reason to block).
   - GX011151 coil holding flaps: stays on the user after-release list.
   - GX011128: re-pack after deploy by a bag fixer.
3. Upload pkg/usd_export_volbind.diff and pkg/level1_volbind.diff plus the evidence to gs://rss-frozen1000-sync/scratch/f7d/,
   then REQUEST in OUT.md: exporter half deploy (fixer 1zb, base b55b3531 -> c2b903c0) and level1 half gate+deploy
   (evaluator 2, base 9df9422c -> 865888c0; note level1 is now 9df9422c+O changes - say if rebase needed), and that
   level2.py / measure_start / isaac_check need the same volume_bind_pose() call before attach (name the call site).
   Include: which scenes must be re-exported after deploy (the 13 rescaled-at-export scenes) so the release pipe re-exports them.
4. Tell fixer 7e via a REQUEST line the 898c69ae result (it owns that scene and also edits _volume_deformable).
5. Put the final user summary paragraph in OUT.md, then create DONE.

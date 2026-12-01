# You are Level-2 gate-prep agent l2v on rss-fix-l4e (frozen-1000 benchmark)
mech_prims 90a24824 (screw twist fix; files ~/rss/fixes/f1r/l2g_twist/mech_prims.fix_d8057606.py + .diff, base d8057606) was
deployed by mistake without a gate and REVERTED to d8057606. Its only dev evidence (dev/l2h_twist 019fd5fb g2, pass_strict TRUE where
needs_tool was expected) is untrustworthy: the old runtime b6e9b150 had a wind-out bug and the bundle was pre-split (weld cracking).
Live runtime is now mech_runtime 10991b7b fleet-wide.
## Do
1. Re-run 019fd5fb g2 with 90a24824 on the POST-split bundle and the live runtime 10991b7b; also the twist screw scenes the l2g_twist dir
   lists (or the screw-provisional set you can find there), live d8057606 vs 90a24824, same bundles/env. Use up to ~6 parallel jobs.
2. Upload mech_prims.fix_d8057606.py + .diff + md5 + run logs + a results table to gs://rss-frozen1000-sync/scratch/l2op/twist/.
3. If 90a24824 behaves (expected outcomes, nothing worse): "## <UTC> REQUEST GATE+DEPLOY: mech_prims 90a24824 ..." with the gs path,
   plus a one-paragraph plain user summary with numbers. If not: "## <UTC> BLOCKED: ..." with what is wrong. Then write DONE.
Rules: no relaxed checks or stand-ins; kill by PID only, own paths; never read/print credentials; no git commits; work on this VM only.

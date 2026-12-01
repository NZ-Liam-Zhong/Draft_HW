# Shared-file owners (2026-11-13). Only the owner deploys; everyone else sends the owner a diff.
Deploy only through: python3 /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/deploy/shared_deploy.py deploy --file <rel to ~/rss> --src <new> --base <current md5-8> --owner <agent id>
(It takes a bucket lock, writes only over --base, keeps a .bak_<md5> backup, swaps atomically and records the deploy in the ledger.)

| Files | Owner |
|---|---|
| isaac_doab/doab_eval.py, level1.py, twin_info.py, measure_start.py | evaluator 2 (successor of a61367a9b91a95434, from 2026-11-14 ~03:10Z; deploys as --owner evaluator2) |
| isaac_doab/level2/level2.py, planner.py, planner_lib.py, primitives.py, gripper.py, level2gap/* | Level 2 operator L2h / #5 (successor of L2g, from 2026-11-14 ~05:15Z; deploys as --owner l2op5) (also isaac_doab/level2gap/mech_prims.py, gap_connector.py, run_gap.py) |
| isaac_doab/level2/mech_runtime.py, robosimstudio library (mechanisms, entity, usd_export, materials), rss_isaac_export (usd_export.py, roundtrip.py, ...) | fixer 1zb (successor of fixer 1z aa8a0168c24cefe1f, from 2026-11-14 ~03:50Z; deploys as --owner fixer1zb) |
| film_reexport/pipe on l4g/l4i, soft_contact patch | film agent ae01b5308bd9551b6 |
| m34 orchestrator / runner on l4k | rebuild agent a26efe0da8d738cc2 |
| NAS Usable_Scenes_1278 and its index files | release agent a9a5d1626ca41b2b5 |

Desktop CSVs that several agents write (frozen1000_HUMAN_REVIEW.csv, *_status.csv, doability_l1_*_results.csv):
read-modify-write only while holding `flock ~/Desktop/.<csvname>.lock`, then write a temp file and mv it into place. Never rewrite the file from an older copy held in memory.
| eval converter convert_eval_r4 (fixes_staged/_exporter) | fixer 5 adc50ba2627a1f16a |

FLEET RULE (2026-11-13, after 3 incidents): NEVER use `pkill -f` or a broad `pkill`. Over ssh it matches its own command line, and on shared VMs it kills other agents' jobs. Kill by PID only: take a `ps` listing, filter it to your OWN lane's command paths, then `kill <pid>`.
- 2026-11-14T04:31Z coordinator: rss-fix-l4m STOPPED (idle, no fixer work left). Start with: gcloud compute instances start rss-fix-l4m --zone asia-southeast1-c --project domino-514406 (from the laptop). shared_deploy will skip it while stopped; run 'shared_deploy.py status' after restart and redeploy any drifted files.

GATES vs LEVEL 2 on l4i (coordinator, user-approved 2026-11-14): Level 2 gap ops may use l4i, at most 2 (LEVEL2GAP_ABS_CAP=2). Gates take priority: BEFORE any gate the gate owner (evaluator / fixer 1zb) runs `touch ~/rss/doab_level2gap/HOLD` on l4i (batch_gap >= dc75721a: no new gap starts while it exists; running ops finish) and waits for the GPU to clear; remove the HOLD after the gate. The same HOLD path works on any VM. (Worker launch on l4i was denied by the permission classifier twice on 2026-11-14 -- not running until permitted.)
- 2026-11-14T04:46Z coordinator: rss-fix-l4m restarted for fixer 1am (F-bucket rows).
- 2026-11-14T04:55Z coordinator: r4_stage.sh truncates DIFF.patch to 0 bytes. After staging, regenerate DIFF.patch and check it is non-empty; the release agent rejects empty DIFFs.
- 2026-11-14T05:56Z coordinator: rss-fix-l4m STOPPED again (fixer 1am done, idle). On restart: update ~/.ssh/config HostName (external IP changes), then shared_deploy status and redeploy drift (isaac_pack_new 3d017466 may be missing there).
- 2026-11-14T06:07Z coordinator: l4m (stopped) also misses level2.py bb1f303d (crease hook; base 576a231e). Redeploy on restart.
- 2026-11-14T06:11Z coordinator: isaac_pack_new.py is 31400aa0 on l4f/l4g/l4h (nested-bag frame fix). l4m fixes1y still 3d017466; redeploy on restart.

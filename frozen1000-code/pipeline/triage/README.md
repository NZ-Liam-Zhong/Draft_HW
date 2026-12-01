# Triage and re-run job tooling (v3, 2026-11-21)

All runs used pool jobs (`coordinator_tools/POOL.md`), the live toolkit on the hosts, and recorded toolkit md5s per job.

| Folder | Run | Report |
|---|---|---|
| `triage_v3/` | v3 triage: L1 x1 on the settled goal for all 1000 (jobs `4_v3t_b*`); `mkjob*.sh`, `post.sh`, `waitall*.sh`, `collect.py`, job package `pkg/` (run_triage.sh, triage_summary.py), one example job file | `TRIAGE.md` here, `v3_tasks/reports/TRIAGE.md` |
| `v3r_rerun1/` | re-run 1b on live v3 graders (`4_v3r_r00..r56`): fetchgoals.py, mkjob.sh, poster.sh, post.sh, wait.sh, pkg/run_rerun.sh | `v3_tasks/reports/helper_reports/rerun1b.md`, `RERUN1.md` |
| `v3s_rerun2/` | re-run 2 with full twin staging (`4_v3s_s00..s10`): mkjob, up, run_triage, collect, merge | `helper_reports/rerun2.md`, `RERUN2.md` |
| `v3e_evalrun/` | eval-package run (`4_v3e_*`): mkjob.sh, precheck.sh, collect_eval.py, tk/ (= `gs://.../jobpool/inputs/v3e/tk/v3e_tk.tgz` contents) | `helper_reports/evalrun.md`, `EVALRUN.md` |
| `fx3_goalfix/` | goal fix (v3g) + FIX3 (v3f) rounds: apply.py, parse_res.py, poll.sh, collect.sh, update_labels.py, write_summary.py; job packages pkg2/pkg3/pkgE/pkgG | `helper_reports/goalfix.md`, `fix3.md`, `GOALFIX.md` |

Dev grader copies that some packages carried (`tk_dev/`) are not duplicated here; the live graders are in `isaac_doab/`.
Job input tarballs, goals and results stay in `gs://rss-frozen1000-sync/jobpool/{inputs,out}/v3*/` and `gs://.../scratch/rewrite_v3/goals/`.

# pipeline/ (snapshot 2026-11-30, tag pipeline-20261130; previous pipeline-20261129)

Checking/validation pipeline for the frozen-1000 scenes. Overview and how to run each step: `PIPELINE.md`.

| Folder | What | Source |
|---|---|---|
| `graders/` | pointer to the live graders in `isaac_doab/` (md5 table) + the grader v3 delivery record | VMs `~/rss/isaac_doab`, coordinator scratchpad `grader_v3/deliver` |
| `v3_tasks/` | v3 task rewrite: rubric, method prompts, tools, reports, 1000 `task.json` (re-pulled 11-30), repaired goals (JSON + npy manifest), fix round 4 + simplifications (`fix4/`), index, labels, goal map | `gs://rss-frozen1000-sync/scratch/rewrite_v3/{v3,goals}/`, coordinator scratchpad `rubric/`, `rewrite/` |
| `level2/` | combined L2 job (fgrip + robustness, task objects only), carry test v2 (`carry2`, `carry2j`), tool-use P2 upload (`carry2_tool`), reach, placement; older L2 tracks + STATUS generator | `gs://.../jobpool/inputs/l2op/{objchk,carry2,carry2j,carry2_tool}/`, `gs://.../scratch/l2op/pipeline/` |
| `status/` | dated snapshots of the 1000-row L1/L2 `STATUS.tsv` | `gs://.../scratch/l2op/STATUS.tsv` |
| `runtime_fixes/` | grader/runtime fix CANDIDATES not yet deployed (`snapfix/`: snap welds as force-capped holds, patch ef427c43) | coordinator scratchpad `snapdbg/` |
| `dev_tools/` | Level 2 tools under development, NOT deployed: `tool_use/` (screwdriver step), `packing/` (in-sim bag packing) | coordinator scratchpad `tools2/`, `pack/dev/` |
| `triage/` | v3 triage and re-run job tooling (job generators, posters, collectors, job packages) | coordinator scratchpad `triage/`, `rewrite/fx3job/`, `/tmp/v3*` work dirs |

Elsewhere in this repo: `isaac_doab/regress{,_T}/`, `release/scripts/`, `l1rs/`, `coordinator_tools/` (+ `helpers/helper.sh`),
`film_reexport/pipe/`, `docs/` (latest handover `docs/HANDOVER_2026-11-30.md`).

Not included on purpose: credentials, scene data (USD, npy, textures, videos), tarballs, logs, run outputs, `.bak_*`/`.pre_*`/`.vN` backups.

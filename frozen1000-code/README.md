# frozen1000-code

Code we run for the frozen-1000 benchmark, snapshotted from the LIVE copies
(2026-11-16; refreshed 2026-11-17, see `docs/LIVE_2026-11-17.md`, tag `live-20261117`). Upstream RoboSimStudio + our mechanisms layer is a separate repo
(`~/robosimstudio`, branch `ours/live`, 2026-11-17 refresh on `ours/live-20261117`).

| Folder | Live location | Notes |
|---|---|---|
| `rss_real2sim_pipeline/` | GCP VMs `~/rss/rss_real2sim_pipeline` (snapshot from rss-fix-l4d) | queue/, r3d/, runner/, deploy/, rss_isaac_export/ (usd_export, crease, soft_gap/inset, validate/roundtrip/isaac_check/grain_check) |
| `isaac_doab/` | VMs `~/rss/isaac_doab` (l4d) | level1, doab_eval, twin_info, measure_start; `level2/` planner/primitives/mech_runtime/gripper; `level2gap/` gap_connector, mech_prims, run_gap, batch_gap, author. Per-scene graphs live in `~/rss/doab_level2gap/<scene>/graph` (run data, not here). `_pylib/` (vendored wheels) excluded. |
| `vm_rss_scripts/` | VMs `~/rss/*.py,*.sh,*.md` (l4d) | dq/dqq queue, watch, vm_agent, l2op helpers, prompts, install scripts |
| `film_reexport/tools`, `pipe/` | rss-fix-l4j `~/rss/film_reexport/{tools,pipe}` | fr_* tools, `tools/hooks/`, patched `rss_isaac_export` copy, soft_contact.patch |
| `film_reexport/kit/` | `gs://rss-frozen1000-sync/film_reexport/kit/` | publish_fix.sh (v10) + .md5 + README + LATEST + its MANIFEST |
| `coordinator_tools/` | laptop `~/rss_coordinator/tools` | autoscale, quiet_watch, agentctl, shared_deploy.py, vm_sync.sh, pool_runner, setup_pool_vm, POOL.md |
| `l1rs/` | laptop coordinator scratchpad `l1rs/` | L1 re-score service: orch.py + shim.py + STATE.md |
| `release/` | laptop coordinator scratchpad `release/{scripts,bin}` | release agent scripts; `bin/gcloud` is a relay wrapper |
| `pipeline/` | bucket + coordinator scratchpads (2026-11-29) | v3 tasks/rubric/tools/reports, L2 combined job code, triage/re-run tooling; overview `pipeline/PIPELINE.md` (tag `pipeline-20261129`) |

## How deploys work

Shared evaluator/engine files are deployed with
`coordinator_tools/shared_deploy.py deploy --file <path> --src <new> --base <md5> --owner <agent>`:
it takes a lock in `gs://rss-frozen1000-sync/locks/`, checks the base md5 on each VM,
backs up the old file as `<file>.bak_<md5>` and copies the new one to every fixed VM
(`rss-fix-<name>`). `shared_deploy.py status` shows md5 drift across VMs (the SHARED list
in that file names the deployed files). `vm_sync.sh` computes majority md5s and syncs
other files. Gated files (bridge.py, feedback.py, doab_eval.py, level1.py, ...) need a test pass.

Excluded on purpose: `*.bak_*` backups, logs, run outputs, caches, `.venv`, vendored
`_pylib`, all credentials (`*.env`, keys, tokens). Scripts here read keys from files at run time.

## Snapshot docs and branches (2026-11-17)

- `docs/LIVE_2026-11-17.md`: every live file with md5 and source host (tag `live-20261117`).
- `docs/INVENTORY_2026-11-17.md`: plain-language list of what is deployed, waiting to deploy, parked or dropped.
- `cand/*` branches: one per candidate change that is not deployed (each has a `CANDIDATE.md` with base md5, gate status, evidence).
- `archive/agents_20261117/<host>/<agent>/`: each VM agent's PROMPT.md and OUT.md at the freeze.

## Pipeline snapshot (2026-11-29, tag `pipeline-20261129`)

See `pipeline/README.md` and `pipeline/PIPELINE.md`. Same commit refreshes `release/scripts`, `l1rs/`, `coordinator_tools/` (+ `helpers/`),
`isaac_doab/regress{,_T}/` suite code, `film_reexport/pipe/rss_isaac_export/usd_export.py` (l4j aa0c73d9), and adds `docs/FIXER_BRIEF.md`, `docs/HANDOVER_2026-11-29.md`.

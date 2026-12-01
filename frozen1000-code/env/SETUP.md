# Rebuilding the frozen-1000 runtime from the backup

Everything in our code assumes the live layout `~/rss/...` (paths are hard-coded with `Path.home()/"rss"`,
`~/rss/isaac/bin/python`, `~/rss/robosimstudio/.venv/bin/python`). Rebuild that layout; to test a rebuild next to a
live install, put it in a separate directory and run with `HOME=<that dir>` (see "Side-by-side test" below), or
the code will silently pick up the live `~/rss`.

## 0. Machine
- Ubuntu 22.04, NVIDIA L4 (24 GB), driver 580.178.04 (GCP g2-standard-16/32, `rss-fix-*` VMs, project domino-514406).
- `uv` 0.13.7 in `~/.local/bin` (`curl -LsSf https://astral.sh/uv/install.sh | sh`), Python 3.12.16 (uv-managed).
- `gsutil` with read access to `gs://rss-frozen1000-sync` (inputs: `to_gcp/`, `film_reexport/`, `fixes_staged/`, `jobpool/`).
- NAS (release target only): `/mnt/nas/Finished_Scenes/Usable_Scenes_1278` (laptop; never written by VMs).

## 1. Layout (repo -> ~/rss)
| ~/rss path | from |
|---|---|
| `rss/robosimstudio/` | `~/robosimstudio` branch `ours/live` (RoboSimStudio upstream d474a18 + our mechanisms/engine edits) |
| `rss/rss_real2sim_pipeline/` | `frozen1000-code/rss_real2sim_pipeline/` (fleet exporter `rss_isaac_export`, runner, queue, r3d, deploy) |
| `rss/isaac_doab/` | `frozen1000-code/isaac_doab/` (L1/L2 evaluators) + `level2gap/_pylib` (step 4) |
| `rss/film_reexport/{tools,pipe,kit}` | `frozen1000-code/film_reexport/` (film pipe = fleet exporter + `tools/soft_contact.patch`; the same code ships as `gs://rss-frozen1000-sync/film_reexport/kit/filmtk_<md5>.tgz`, LATEST 6355aa7e) |
| `rss/*.py, rss/*.sh, rss/prompt_*.md` | `frozen1000-code/vm_rss_scripts/` (dq/dqq queue, op_start, l2op_common, group_ops, watch, vm_agent, install_*) |
| `rss/l1rs/svc.py`, `rss/l1eval/tools/` | `frozen1000-code/l1rs/svc.py`, `frozen1000-code/l1eval/tools/` |
| `rss/gap_src/graph-as-policy` | `git clone https://github.com/KeplerC/graph-as-policy.git && git checkout 09e45f8de27bc1a29629382ed7c2b9b4b384b3d6` (tip of branch `agentic-r2s2r` on 2026-11-16; NOT vendored, 42 MB; if the branch is rewritten, the commit may vanish: a copy also ships inside every L2 pool toolkit tarball under `gs://rss-frozen1000-sync/jobpool/inputs/`) |
| `rss/isaac/` | Isaac Sim venv (step 3) |
| `rss/runner/` (creation hosts only) | `rss_real2sim_pipeline/runner/{isaac_try_c.sh,lint_scene.py,lint_scene.sh}`, hosts/ (exportd, AutoDL setup) |

Laptop-side tools: `coordinator_tools/` -> `~/rss_coordinator/tools`, `release/` and `l1rs/{orch,shim}.py` -> coordinator scratchpad.

## 2. RoboSimStudio venv (`~/rss/robosimstudio/.venv`)
```
cd ~/rss/robosimstudio            # checkout of ours/live
uv sync --frozen --python 3.12 --extra superdex     # uv.lock pins everything; superdex-physics==1.0.0 is on PyPI
uv pip install usd-core newton-usd-schemas
uv pip freeze | diff - <(grep -v '^#' ~/frozen1000-code/env/robosimstudio-venv.txt)   # must match (bar the -e line)
```
`env/robosimstudio-venv.txt` is the exact live freeze (102 pkgs; git pins: jaxls@50a58be, pyroki@95afccc).
The optional `rss_mechanisms` controller package is NOT installed live (exporter stamps version 0.2.0 by default);
its source is in `archive/laptop/dev/rss_mechanisms`.

## 3. Isaac Sim 6.2 venv (`~/rss/isaac`)
```
uv venv --python 3.12 ~/rss/isaac
uv pip install --no-deps --python ~/rss/isaac/bin/python -r <(grep -v '^#' ~/frozen1000-code/env/isaac-python.txt) \
   --extra-index-url https://pypi.nvidia.com --index-strategy unsafe-best-match
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
```
`env/isaac-python.txt` = exact live freeze (169 pkgs incl. isaacsim 6.2.0.0, torch 2.11.0, newton 1.6.1, mujoco 3.15.0).
`--no-deps` is required: live has mujoco 3.15.0 although isaacsim-core 6.2.0.0 declares mujoco==3.12.0, so a normal
resolve of the freeze is "unsatisfiable". (Verified 2026-11-16 on rss-fix-l4f: the rebuilt venv's freeze equals the
file, `import isaacsim` ok, ~20 min with a warm uv cache.)

## 4. level2gap `_pylib` (graph author only)
`uv pip install --target ~/rss/isaac_doab/level2gap/_pylib -r ~/frozen1000-code/env/level2gap-pylib.txt`
(anthropic 2.8.0 + deps, all third-party; author.py needs an API key file at run time, never committed).

## 5. Running one scene (what the fleet does)
Inputs per scene: `gs://rss-frozen1000-sync/to_gcp/doability/<sid>/{twin,isaac,level1/doability/goal.json}`; film-fixed scenes:
`gs://rss-frozen1000-sync/film_reexport/out/<sid>/VERIFY.json` names the twin (`FR_TWIN_URL`/fixes_staged), goal (`FR_L1_GOAL`) and env.
```
R=~/rss/film_reexport; cd ~/rss/robosimstudio
PYTHONPATH=$R/pipe:$R/tools/hooks:$HOME/rss/robosimstudio .venv/bin/python -m rss_isaac_export <twin> --out <out> --settle 100 [--cloth-rest-bend flat]
~/rss/isaac/bin/python $R/pipe/rss_isaac_export/isaac_check.py <out> --gpu 0
~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle <out> --twin <twin> --goal <goal.json> --out <l1out>
```
Level 2: `isaac_doab/level2gap/run_gap.py` (graphs in `~/rss/doab_level2gap/<sid>/graph`, released with the scene).

## Side-by-side test (what the 2026-11-16 smoke test did)
```
T=~/backup_test/home; mkdir -p $T/rss; ln -s ~/.cache $T/.cache; ln -s ~/.local $T/.local   # caches + uv only
# clone frozen1000-code + robosimstudio(ours/live) from git bundles, lay out $T/rss as in step 1, build venvs per 2-3
HOME=$T bash -c '...commands of step 5...'
```

## Starting a stopped fixed VM (l4g, l4h, ...)
Stopped VMs miss deploys. Right after boot, before anything else: create `~/rss/pool_runner/HOLD_SYNC` (pool_runner
then claims nothing), check `crontab -l` and running `pool_runner`/`vm_agent.py` loops and stop them by PID, do not
run vm_sync. Copy what is needed, then stop the VM again.

## Smoke test record (2026-11-16, rss-fix-l4f, HOME=~/backup_test/home, repos cloned from git bundles 17d3e34 / 26575a3)
Scene egoinfinity__00be8c5b61e74e00a2a598187f1d63e3 (released FIX+FILM, kit 6355aa7e; twin + goal from
`film_reexport/kit_inputs/<sid>/20261115T194507Z/`): export rc 0 (~1 min, --settle 100 --cloth-rest-bend flat),
isaac_check ok/strict_ok/deformables_ok = released, Level 1 PASS 12/12 = released; scene.usda md5 4bdaa786 vs released
6f326862 (settle nondeterminism). L2: graph_check on `level2gap/graphs/<sid>` with graph-as-policy cloned fresh at 09e45f8:
ok, 0 errors, 9 groups. Nothing borrowed from ~/rss except the uv cache (~/.cache, ~/.local symlinked); the Warp
export fell back from CUDA-graph capture to eager once (same results).

## graph-as-policy (pinned)
Private mirror: https://github.com/runtime-si/graph-as-policy-mirror (Apache-2.0, mirrored 2026-11-16 from github.com/KeplerC/graph-as-policy).
Pinned commit: 09e45f8 (branch agentic-r2s2r; tag frozen1000-pin-09e45f8). Clone with:
`git clone https://github.com/runtime-si/graph-as-policy-mirror.git && git -C graph-as-policy-mirror checkout frozen1000-pin-09e45f8`

# Frozen-1000 code inventory, 2026-11-17 (development freeze)

This page lists what code exists, in plain words: what is **running now**, what is **built and waiting to be switched on**,
and what was **set aside**. Every item points to where its code now lives in git, so nothing exists only on a VM.

Two repositories hold everything:
- **frozen1000-code** (this repo): the real-to-sim pipeline, the exporter, the Level 1 / Level 2 evaluators, film tools,
  coordinator and release scripts. Live snapshot = branch `main`, tag `live-20261117`.
- **robosimstudio** (`~/robosimstudio`, our RoboSimStudio fork): the simulation engine and mechanism layer.
  Live snapshot = branch `ours/live-20261117` (tag `live-20261117`), made from `ours/live`.

Words used below:
- **md5**: a fingerprint of a file (first 8 characters). Same md5 = byte-identical file.
- **gate**: the test pass a change must clear before it is deployed (A/B runs against the live version on a fixed scene set).
- **L1 / L2**: Level 1 checks whether a scene's goal state is stable and scored correctly; Level 2 checks a robot can do the task.

---

## 1. DEPLOYED (the live baseline)

Taken from the 8 reachable fixed VMs (rss-fix-l4, l4b, l4d, l4e, l4f, l4i, l4j, l4k). All of them run identical copies of
every shared file (no drift). l4g, l4h and l4m were unreachable (stopped). Full file-by-file table with md5 and source host:
`docs/LIVE_2026-11-17.md`.

| Component | What it does | Key live files (md5) | Where in git |
|---|---|---|---|
| Exporter (`rss_isaac_export`) | Turns a RoboSimStudio twin into an Isaac Sim scene (USD): rigid parts, films, rods, bands, creases, latches, seals | usd_export e93054d5, crease 9ee9c714, latch_runtime c7fe60ec, soft_gap 9b32e162, soft_inset 04561daa, isaac_check a81883ce, validate 4008655d | `rss_real2sim_pipeline/rss_isaac_export/` |
| Real-to-sim pipeline | Job queue, capture conversion, runners that build and export twins | (unchanged since 11-16) | `rss_real2sim_pipeline/` |
| Level 1 evaluator | Puts the scene in its goal state, simulates, and scores each success check | level1 97b6dd0f, doab_eval f4912395, twin_info dd087855, measure_start 85838bd0 | `isaac_doab/` |
| Level 2 (robot tasks) | Planner, grippers, primitives and the mechanism runtime (snaps, screws, seals, tape) | level2 56585f70, mech_runtime 25d55477, planner d51572a8, planner_lib e482f59c, primitives f62ec852, gripper 475e19ab | `isaac_doab/level2/` |
| Level 2 gap connector | Turns a task graph into robot steps; includes slide_to, park/port, stick_lay, soft_unplug | gap_connector c7fc8d83, mech_prims 33194b24, run_gap 9e058c7a, author ddebce4f, ext_patches 48d2757f | `isaac_doab/level2gap/` |
| Simulation engine (robosimstudio) | SuperDex soft-body bridge (GATE N: no NaN rigid world), dynamic mirror, force feedback (GATE A), mechanisms | bridge 1ddd8bde, mirror 0252c7fd, feedback a78df376, core/mechanisms 77b6aeb3, scene/mechanisms 89cc6957, scene/entity b0910651, rigid/entity 9aed5862 | `~/robosimstudio` branch `ours/live-20261117` |
| Film re-export tools | Re-exports film/bag scenes, bag drop test, crease/latch helpers | fr_* tools, bag_test 4955aabe; film pipe usd_export 75b7c925 (= fleet exporter + `tools/soft_contact.patch`) | `film_reexport/tools/`, `film_reexport/pipe/` |
| Film publish kit | Publishes a fixed film scene after its gate (L1, isaac_check, fleet pairing) | publish_fix.sh v10 cb0cd890; LATEST = filmtk_eb9190e3 (its code equals `film_reexport/tools` + `pipe`) | `film_reexport/kit/` |
| VM scripts | Queue (dq/dqq), watchers, VM agent launcher, L2 helpers, install scripts | | `vm_rss_scripts/` |
| Coordinator tools (laptop) | Autoscaling, quiet watch, agent control, shared deploy (md5-checked deploys with gates), VM sync, pool runner, cost watch | shared_deploy.py, vm_sync.sh, pool_runner.sh, cost_watch.sh … | `coordinator_tools/` |
| L1 re-score service | Re-scores released fixes with their released goal | l1rs/orch.py, shim.py, STATE.md | `l1rs/` |
| Release scripts | Assemble and move releases, fixes_staged_check (fixers run it before every request) | release/scripts/*, bin/gcloud (relay wrapper) | `release/` |

---

## 2. WAITING TO DEPLOY (candidate branches)

Each candidate is its own branch named `cand/<name>`. Each branch holds a `CANDIDATE.md` (base md5, gate status, evidence path)
and the evidence package under `candidates/<name>/` (frozen1000-code) or `_candidate/<name>/` (robosimstudio). Where the
candidate's base is today's live file, the file is also replaced in place on the branch, so `git diff main cand/<name>`
shows exactly the change. Gate status is as of the evaluator log at the freeze (`~/rss_coordinator/state/STATE_evaluator.md`).

### Gate passed, deploy deferred by the freeze
| Branch (repo) | What it does | Base -> candidate | Gate | Evidence |
|---|---|---|---|---|
| `cand/export-det` (frozen1000-code) | Exporting the same twin twice now gives identical rod/band values (computed from the built shape, not a settled one) | fleet usd_export e93054d5 -> f059be61; film pipe 75b7c925 -> c7497897 | **PASSED** (deploy/tests records f059be61 + c7497897, n 25) | gs `scratch/f7c/export_det/` |

### Gate running or partly done
| Branch (repo) | What it does | Base -> candidate | Gate | Evidence |
|---|---|---|---|---|
| `cand/sm3-card-cushion` (robosimstudio) | Thin shells (cards, pouches) get a contact cushion equal to their own radius, so stacked cards stop sinking into each other | bridge 1ddd8bde -> 97fd1e5f (Sm3 merged onto GATE N) | In progress: rigs pass, most scenes within ~3 mm; open item 019ff5d7 cords move more than A/A noise | gs `scratch/f7c2/gateSm3/`; l4j `~/rss/fixes/f7c2/stageNSm3/` |
| `cand/gate-j-backends` (robosimstudio) | Sizes MuJoCo-Warp's constraint buffer to the real contact count, so crowded rigid scenes stop blowing up | backends 4f833c68 -> 951f9785 | In progress: fixes 019fd6ca; 019feb95 drift flag, 3 more repeats posted | gs `scratch/f7c2/gateJ/` |
| `cand/screw-clamp` (both repos) | Screws can clamp the parts they pass through (stick until a set torque, then slip) | robosimstudio mechanisms/specs (+ new clamp_friction.py); exporter f059be61 -> 9d6cdbbf (built on `cand/export-det`); mech_runtime 25d55477 -> f140d80a | In progress: 10 identity scenes OK; 7 target/generated re-runs posted | gs `scratch/f7c/screw_clamp_gate/` |
| `cand/doab-eval-fpen` (frozen1000-code) | The grader stops counting a film point that merely rests in an item's wall as "inside" it (fixes false containment fails) | doab_eval f4912395 -> c35bc075 | In progress: offline test PASS, 2 scenes FAIL->PASS, none worse; 1 L1-suite timeout being triaged | gs `scratch/tri1/gate_fpen/` |
| `cand/level1-switch` (frozen1000-code) | Level 1 sets a switch to the goal's state before scoring, so a wrong power state is caught | level1 97b6dd0f -> e065b31a | In progress: 4/4 scenes OK, negative goal caught; same 1 suite timeout under triage | gs `scratch/film/l1switch/` |

### Built, not yet gated
| Branch (repo) | What it does | Base -> candidate | Status | Evidence |
|---|---|---|---|---|
| `cand/film-kit-v11` (frozen1000-code) | Film publish kit runs Level 1 three times (3/3 PASS, 2/3 FLAKY needs an OK, else FAIL) + kit/tool unit tests | publish_fix.sh cb0cd890 -> 14ad9ec6, new flaky_ok.sh | Offline unit tests 18/18; pool test runs posted; deploy in the next deploy window | gs `scratch/film/pipeline/` |
| `cand/isaac-pack-envelope` (frozen1000-code) | Bag-packing tool counts bonded labels/flaps as part of the item | isaac_pack d60145c7 -> d2b41be7 (job tool, not a fleet file) | Unit tests pass offline; one standing-flap A/B failed to settle; not evaluator-gated | gs `scratch/film/packenv/` |
| `cand/l2c-slide-to-free` (frozen1000-code) | When a grasp is blocked, slide the object to a free spot first (approved 11-14) | gap_connector/mech_prims of 11-14 (stale) | Never gated; owner l2c stopped; l2op wanted to check whether its live slide_to already covers it | l4e `~/rss/l2dev/l2c/ov_*` |

### Work in progress at the freeze (snapshots)
| Branch (repo) | What it is | Status |
|---|---|---|
| `cand/l1-precheck-wip` (frozen1000-code) | f7c's physics-free Level 1 goal precheck (overlaps at goal, unreachable checks, insensitive checks) | f7c still building it; snapshot 2026-11-17T01:55Z |
| `cand/l2op-mech-actuate-wip` (frozen1000-code) | l2op's mechanism actuation tests at export (pull/hold/push back each snap, plug, seal …) | Design + first code; untested |
| `cand/f7c2-l1-pipeline-wip` (frozen1000-code) | f7c2's sourced-material library + lint, and cross-sim rest parity (RoboSimStudio vs Isaac) | Unit tests OK, validation pool jobs posted |

---

## 3. PARKED / ABANDONED

Sources: `~/rss_coordinator/HANDOVER.md`, `~/rss_coordinator/morning_log_20261115.md`, the evaluator log and the agents' OUT.md files.

| Item | Status | Why | Where the code is |
|---|---|---|---|
| 8b05 band springs (more solver iterations for elastic bands) | **PARKED** | PhysX applies the iteration count scene-wide, so it also changes every film and seal (morning log 15:17Z, option D). Re-run after the sourced film moduli land (HANDOVER, user decision 11-16 18:00Z). | `cand/band-springs-8b05` |
| f7e soft-pile friction stick (scene 898c69ae) | **WAITING / likely parked** | Holds only the bottom layer; the pile needs packet-on-packet friction, which the user parked. f7e recommends keeping 898c69ae outside Usable. Package is on an old base and would need a rebase. | `cand/f7e-friction-stick` |
| Hex-key driven tool (L2) | **PAUSED** | The key turns in the socket but the screw head never moves (no contact between key and head); waiting on tri1 to check the scene's collision setup. | `cand/l2op-hex-key` |
| restR (soft rest offset from film radius) | **DROPPED** (11-16 18:13Z) | Not needed for its target scene 81aae and less stable at 6 s. | `cand/restR-dropped` |
| yam_home (fold the scene's YAM arms away before L2) | **DROPPED** by l2op | The arm's root joint has no drive effect in the runtime; folding the other joints helped no scene. | `cand/l2op-yam-home-dropped` |
| l2op thin-sheet slide / drape variants | Superseded | `slide_to` passed its gate and is live; the older variants were never gated. | `cand/l2op-film` |
| Sm2 (fixed 0.5 mm shell smoothing) | **FAILED gate**, replaced by Sm3 | Left the solver unconverged; pouches toppled. | evidence inside `cand/sm3-card-cushion` |
| 019ff4e1 collar (f7c2 decision) | **PARKED until after the freeze** | The VBD path cannot hand a faithful film load to a light MuJoCo body; recommendation: run that film on SuperDex. | see f7c2 OUT.md (`archive/agents_20261117/rss-fix-l4j/f7c2/OUT.md`) |
| 898c69ae packet-on-packet friction | **PARKED by the user** | Scene stays outside Usable. | — |
| 83 fake-gauge film scenes | **Left as they are** (user 11-16 ~19:40Z) | Priority is finishing L1, then L2. | — (no code) |
| EM1-0770 / 0796 lid-slide graphs (`slide_to_edge(edge=)`) | Open L2 work, not a deploy gap | Ported variant passed no group; graphs kept unpublished. | l2op OUT.md (11-16 23:55Z); older copies under `wip/` |
| Other WIP lanes from the 11-16 audit (A1c variants, tape snaps GX011112, l2a/l2d experiments …) | Preserved, not candidates | Superseded or never requested; listed in `docs/divergence/DIVERGENCE.md`. | `wip/<vm>/…` on `main` |

Agent notes at the freeze (each VM agent's PROMPT.md and OUT.md) are in `archive/agents_20261117/<host>/<agent>/`.

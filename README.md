# Draft_HW: RoboSimStudio and Frozen-1000

A research workspace for reconstructing real-world manipulation tasks in
simulation and evaluating the resulting scenes. It brings together the
**RoboSimStudio runtime** and a **Frozen-1000 benchmark code snapshot** covering
scene export, validation, task evaluation, and release tooling.

Start with the runtime to build or inspect a scene. Start with the Frozen-1000
pipeline documentation to understand how reconstructed scenes are checked and
labelled.

## Start here

| Goal | Entry point |
| --- | --- |
| Install the simulator and run a first scene | [Runtime installation guide](robosimstudio-runtime/examples/install.md) |
| Learn the scene API | [Getting started](robosimstudio-runtime/examples/00_getting_started/README.md) |
| Explore materials, robots, tasks, and policies | [Examples index](robosimstudio-runtime/examples/README.md) |
| Reconstruct a scene interactively | [Live scene editing](robosimstudio-runtime/examples/live/README.md) |
| Understand the Frozen-1000 workflow | [Pipeline overview](frozen1000-code/pipeline/PIPELINE.md) |
| Export a twin to an Isaac-compatible USD bundle | [Exporter documentation](frozen1000-code/rss_real2sim_pipeline/README.md) |
| Understand contact-only task execution | [Level 2 harness](frozen1000-code/isaac_doab/level2/README.md) |

## How the components fit together

```mermaid
flowchart LR
    A[Real-world video or reference] --> B[RoboSimStudio twin]
    B --> C[Build and simulate in Newton]
    C --> D[Export USD bundle]
    D --> E[Level 1: goal-state validation]
    E --> F[Level 2: contact-only doability]
    F --> G[Scene labels and release artifacts]
```

RoboSimStudio provides scene construction, physics, visualization, and interaction.
The Frozen-1000 tools use reconstructed twins and exported bundles to evaluate
physical goal states and task outcomes. Engine-specific cases follow the paths
documented in the pipeline; for example, MPM grain scenes require Newton rather
than treating PhysX results as equivalent.

## Repository layout

```text
Draft_HW/
├── robosimstudio-runtime/       # Simulator, materials, studio, agents, and examples
│   ├── robosimstudio/          # Core scene and simulation API
│   ├── robosimstudio_materials/ # Deformable materials and material-specific backends
│   ├── robosimstudio_studio/   # Browser-based scene viewer and controls
│   ├── robosimstudio_real2sim_agent/
│   ├── robosimstudio_policy_agent/
│   ├── robosimstudio_bench/    # Runtime task definitions, scoring, and run harness
│   ├── examples/              # Numbered examples and live scene editing
│   ├── scripts/               # Test runner, recording, and utility scripts
│   └── tests/                 # Runtime regression tests
└── frozen1000-code/            # Benchmark and infrastructure code snapshots
    ├── rss_real2sim_pipeline/ # Twin export, validation, and pipeline tooling
    ├── isaac_doab/            # Isaac evaluation and floating-gripper execution
    ├── pipeline/              # v3 tasks, goals, labels, status, and job tooling
    ├── coordinator_tools/     # Fleet coordination and shared-file deployment
    ├── film_reexport/         # Film/soft-material export and publishing tools
    ├── l1rs/                  # Level 1 re-scoring service
    ├── release/               # Release, integrity checking, and rollback scripts
    ├── docs/                  # Snapshot inventories, schemas, and handover notes
    ├── env/                   # Environment records
    ├── archive/               # Historical development copies and records
    └── wip/                   # Work-in-progress implementations
```

The root is an overview of these two components. Python package installation is
configured in
[`robosimstudio-runtime/pyproject.toml`](robosimstudio-runtime/pyproject.toml).
The runtime's `robosimstudio_bench` package and the Frozen-1000 evaluation
pipeline have their own entry points and documentation.

## Quick start: run RoboSimStudio

The documented development and test platform is **Linux x86-64 with Python
3.12**. An NVIDIA GPU is optional for supported runtime scenes. The runtime
installation guide records Windows and macOS as untested, and lists which
materials need a GPU or an optional physics backend.

The commands below use a Bash-compatible shell and
[`uv`](https://docs.astral.sh/uv/).

### 1. Clone this workspace

```bash
git clone https://github.com/NZ-Liam-Zhong/Draft_HW.git
cd Draft_HW/robosimstudio-runtime
```

Run the remaining runtime commands from `robosimstudio-runtime/`.

### 2. Create the environment and open a scene

For the default environment:

```bash
uv sync
uv run examples/00_getting_started/00_hello_world.py
```

The example builds a bench, a Panda arm, and a cube, then opens the browser
studio. The first run also initializes the required simulation dependencies.

The default `rtx` dependency group includes the OVRTX renderer, a download of
approximately 1.8 GB. To leave it out consistently, set `UV_NO_GROUP=rtx` before
both setup and later `uv run` commands.

For a machine without a GPU:

```bash
export UV_NO_GROUP=rtx
uv sync --extra cpu
uv run --extra cpu examples/00_getting_started/00_hello_world.py
```

The `cpu` extra adds SuperDex for supported deformable scenes. CPU support has
material-specific limits; see the
[CPU compatibility table](robosimstudio-runtime/examples/install.md#which-materials-run-without-a-gpu).
Use Python 3.12 for SuperDex, and check the installation guide before using an
ARM64 host.

### 3. Inspect the selected device and renderer

```bash
uv run python -m robosimstudio.machine
```

RoboSimStudio selects the device and renderer automatically. The
`ROBOSIMSTUDIO_DEVICE` and `ROBOSIMSTUDIO_RENDERER` environment variables provide
explicit overrides; their supported values are documented in the
[installation guide](robosimstudio-runtime/examples/install.md#choosing-the-device-and-renderer).

Optional extras include `superdex`, `usd`, `genesis`, `gap`, `curobo`,
`lerobot-feetech`, and `dev`. Install only the extras required by the selected
example. The guide recommends a separate environment for Genesis.

## Frozen-1000 benchmark workflow

[`frozen1000-code/`](frozen1000-code/README.md) preserves benchmark code and
operational snapshots, including the November 17 and November 30, 2026 snapshots.
Its scripts contain assumptions about the recorded runtime revision, Isaac
installation, directory layout, and fleet environment. Check the
[pipeline overview](frozen1000-code/pipeline/PIPELINE.md) for those requirements
before reproducing a benchmark run.

| Stage | Purpose | Main code or documentation |
| --- | --- | --- |
| Scene reconstruction | Build a twin with `scene.py`, assets, and a scene report | [Live editor](robosimstudio-runtime/examples/live/README.md) |
| Export and import checks | Write an Isaac-compatible USD bundle and check its structure and behavior | [Exporter](frozen1000-code/rss_real2sim_pipeline/README.md) |
| Level 1 | Evaluate the settled goal state, negative controls, and robustness | [Pipeline: Level 1](frozen1000-code/pipeline/PIPELINE.md#3-level-1-on-the-v3-task) |
| Level 2 | Test contact-only floating-gripper doability; run related robustness, reach, placement, and carry checks | [Level 2 harness](frozen1000-code/isaac_doab/level2/README.md) and [combined jobs](frozen1000-code/pipeline/PIPELINE.md#4-combined-level-2-job) |
| Tasks and labels | Maintain v3 task definitions, goals, outcome labels, and dated status tables | [`pipeline/v3_tasks/`](frozen1000-code/pipeline/v3_tasks/) and [`pipeline/status/`](frozen1000-code/pipeline/status/) |
| Release | Assemble scene packages, check integrity, publish, and support rollback | [`release/`](frozen1000-code/release/) |

Level 2 constrains object motion to gripper contact and records validity checks
such as palm contact and finger forces. Its doability results should be read
with the harness's documented rules and limitations. Reach and robot placement
are separate diagnostics in the combined pipeline.

### Export an existing twin

With a compatible RoboSimStudio environment and the USD dependencies already
installed, the exporter can be added to the Python path without installing the
entire benchmark snapshot as a package:

```bash
# Run from the Draft_HW repository root.
REPO_ROOT="$PWD"
RUNTIME_PY="$REPO_ROOT/robosimstudio-runtime/.venv/bin/python"
export PYTHONPATH="$REPO_ROOT/frozen1000-code/rss_real2sim_pipeline${PYTHONPATH:+:$PYTHONPATH}"

"$RUNTIME_PY" -m rss_isaac_export /path/to/twin --out /path/to/bundle
"$RUNTIME_PY" -m rss_isaac_export.roundtrip /path/to/bundle
```

Replace the placeholder paths with an existing twin and an output directory.
The exporter accepts either a twin folder containing `scene.py` or the scene
file itself. It writes `scene.usda`, `manifest.json`, referenced assets, and
`validation.json`; the round-trip command produces `roundtrip.json`.

The Isaac/PhysX gate runs separately under an Isaac Python environment on an
appropriate GPU host. See the
[exporter guide](frozen1000-code/rss_real2sim_pipeline/README.md) for
`isaac_check` and `grain_check`, supported material mappings, and the meaning of
each validation report.

### Data and infrastructure needed for full reproduction

This checkout includes code, v3 task definitions, labels, and dated status
records. The complete scene dataset is stored separately. Full reproduction
also requires the relevant twin assets, USD bundles, repaired goal arrays,
reference videos, and a compatible simulation environment. Fleet and release
workflows additionally depend on the configured Google Cloud Storage and NAS
locations and their access permissions.

Historical VM paths and bucket names in the snapshot document the original
setup; adapt them to the environment being used. Candidate fixes and
development tools are identified in the
[pipeline README](frozen1000-code/pipeline/README.md). Directories such as
`archive/` and `wip/` preserve earlier or unfinished work and are not the default
reproduction entry points.

Recorded pass counts, readiness labels, and deployment notes describe their
dated snapshots. Consult the associated task definitions and evidence when
interpreting them; a successful export alone does not establish Level 1 or
Level 2 success.

## Development checks

From `robosimstudio-runtime/`, list or run the test tiers using the runtime's
test runner:

```bash
uv sync --extra dev
uv run python scripts/testrun.py --list
uv run python scripts/testrun.py --tier fast
```

For the CPU-specific tier:

```bash
export UV_NO_GROUP=rtx
uv run --extra cpu python scripts/testrun.py --tier cpu
```

GPU and optional-backend tests have additional requirements. See the
[scripts guide](robosimstudio-runtime/scripts/README.md) and
[runtime contribution guide](robosimstudio-runtime/CONTRIBUTING.md).
Frozen-1000 evaluator regressions are maintained separately under
[`isaac_doab/regress/`](frozen1000-code/isaac_doab/regress/) and
[`isaac_doab/regress_T/`](frozen1000-code/isaac_doab/regress_T/).

## Further reading and attribution

- [RoboSimStudio component README](robosimstudio-runtime/README.md), including
  its upstream project, technical report, and citation.
- [Frozen-1000 snapshot inventory](frozen1000-code/README.md).
- [Frozen-1000 pipeline overview](frozen1000-code/pipeline/PIPELINE.md).
- [Mechanism schema](frozen1000-code/docs/MECHANISM_SCHEMA.md).
- [Dated handover and operational history](frozen1000-code/docs/HANDOVER_2026-11-30.md).

The runtime retains its
[license](robosimstudio-runtime/LICENSE) and
[third-party notices](robosimstudio-runtime/NOTICE). No repository-wide license
is declared at the workspace root; refer to the terms attached to the relevant
component and assets.

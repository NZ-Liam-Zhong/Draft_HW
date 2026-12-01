#!/bin/bash
# GCP rss-fix-l4 (L4, Ubuntu 22.04), adapted 2026-11-12 from brev_setup.sh: uses the laptop backup of the PROD library
# (~/rss/robosimstudio, no git checkout) instead of cloning, and also installs the Claude Code CLI for the runner.
#   ~/rss/robosimstudio        checkout pinned to $RSS_REV, .venv (py3.12, RTX path tracer + SuperDex)
#   ~/rss/isaac                Isaac Sim 6.2 (py3.12)
#   ~/rss/rss_real2sim_pipeline  exporter, checks, runner (copied from the laptop)
#   codex + gemini CLIs         (node 22 via nvm)
# Separate from the AutoDL / EgoInfinity work: nothing here reads or writes autodl-fs.
# Idempotent: markers say a step finished. Log: ~/rss/logs/setup.log
set -uo pipefail
ROOT=$HOME/rss
RSS_REV=${RSS_REV:-d474a18}
mkdir -p $ROOT/logs
export PATH=$HOME/.local/bin:$PATH OMNI_KIT_ACCEPT_EULA=YES
trap 'echo "SETUP_FAILED at line $LINENO"' ERR
set -e
step() { echo; echo "=== $(date -Is) $*"; }

step system packages
# AutoDL and Brev images both ship NVIDIA's Vulkan ICD but not the loader; without it ovrtx and Isaac RTX
# fail with ERROR_INCOMPATIBLE_DRIVER.
if ! ldconfig -p | grep -q "libvulkan.so.1 "; then
  sudo DEBIAN_FRONTEND=noninteractive apt-get update -qq
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libvulkan1 vulkan-tools rsync git >/dev/null
fi
XDG_RUNTIME_DIR=/tmp vulkaninfo --summary 2>/dev/null | grep "deviceName" | sort | uniq -c

step uv
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
uv --version

step robosimstudio
cd $ROOT
cd robosimstudio
if [ ! -f .venv/.rss_installed ]; then
  uv sync --python 3.12 --extra superdex
  uv pip install usd-core newton-usd-schemas
  touch .venv/.rss_installed
fi
.venv/bin/python -c "import robosimstudio, newton, warp as wp; wp.init(); print('rss', robosimstudio.__version__, 'newton', newton.__version__, 'cuda devices', wp.get_cuda_device_count())"
.venv/bin/python -c "import superdex; print('superdex ok')"
.venv/bin/python -c "import ovrtx; print('ovrtx ok')"

step isaac
if [ ! -f $ROOT/isaac/.installed ]; then
  uv venv --clear --python 3.12 $ROOT/isaac
  uv pip install --python $ROOT/isaac/bin/python "isaacsim[all,extscache]==6.2.0.0" \
      --extra-index-url https://pypi.nvidia.com --index-strategy unsafe-best-match
  touch $ROOT/isaac/.installed
fi
$ROOT/isaac/bin/python -c "import importlib.metadata as m; print('isaacsim', m.version('isaacsim'))"

step agent CLIs
export NVM_DIR=$HOME/.nvm
[ -s $NVM_DIR/nvm.sh ] || curl -fsSL https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash >/dev/null
. $NVM_DIR/nvm.sh
nvm ls 22 >/dev/null 2>&1 || nvm install 22 >/dev/null
nvm use 22 >/dev/null
command -v codex >/dev/null || npm install -g @openai/codex >/dev/null 2>&1
command -v gemini >/dev/null || npm install -g @google/gemini-cli >/dev/null 2>&1
echo "codex $(codex --version 2>&1 | tail -1)"; echo "gemini $(gemini --version 2>&1 | tail -1)"

step claude CLI
if [ ! -x $HOME/.claude-cli/bin/claude ]; then npm install -g --prefix $HOME/.claude-cli @anthropic-ai/claude-code >/dev/null 2>&1; fi
$HOME/.claude-cli/bin/claude --version

step disk
df -h $HOME | tail -1
echo "SETUP_DONE"

#!/bin/bash
# RSS batch on an AutoDL container. Everything lives under /root/autodl-fs/rss (shared by every container in the
# region; never /root/autodl-tmp). Never touches /root/autodl-tmp/isaac (read-only reuse), /root/autodl-fs/fixloop,
# simgen_evo, robodojo or any other project's files.
#   shared/robosimstudio   checkout d474a18 + the two local fixes, .venv     (installed once, by the first host)
#   shared/nvm             node 22.23.4 + codex 0.166.0                     (installed once)
#   shared/rss_real2sim_pipeline                                             (copied in by the laptop)
#   hosts/<H>/             this container's results, sources, attempts, runner logs, caches
#   ~/rss -> hosts/<H>; hosts/<H>/robosimstudio -> shared; hosts/<H>/isaac -> /root/autodl-tmp/isaac
# Usage: bash autodl_setup.sh <H> [shared]
set -uo pipefail
H=$1; MODE=${2:-}
A=/root/autodl-fs/rss; S=$A/shared; HD=$A/hosts/$H
log() { echo "=== $(date -Is) $*"; }
trap 'echo "SETUP_FAILED at line $LINENO"' ERR
set -e
export UV_CACHE_DIR=$A/uv-cache UV_LINK_MODE=copy UV_PYTHON_INSTALL_DIR=$A/uv-python PATH=$HOME/.local/bin:$PATH
mkdir -p $S $HD/{results,sources,attempts,runner/logs,trial,cache,nv,dev} $A/uv-cache

log "system packages (Vulkan loader, rsync)"
if ! ldconfig -p | grep -q "libvulkan.so.1 " || ! command -v rsync >/dev/null; then
  DEBIAN_FRONTEND=noninteractive apt-get update -qq >/dev/null 2>&1 || true
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libvulkan1 vulkan-tools rsync >/dev/null
fi
XDG_RUNTIME_DIR=/tmp vulkaninfo --summary 2>/dev/null | grep deviceName | sort | uniq -c || true

log "uv"
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null
uv --version

if [ "$MODE" = shared ]; then
  log "robosimstudio (shared)"
  cd $S
  [ -d robosimstudio/.git ] || git clone -q https://github.com/robosimstudio/robosimstudio.git
  cd robosimstudio && git fetch -q origin && git checkout -q d474a18 && git log --oneline -1
  if [ -f $A/rss_local.diff ] && ! git diff --quiet -- robosimstudio/engines/superdex/bridge.py; then :; else
    [ -f $A/rss_local.diff ] && git apply $A/rss_local.diff && echo "local fixes applied"; fi
  if [ ! -f .venv/.rss_installed ]; then
    uv sync --python 3.12 --extra superdex
    uv pip install usd-core newton-usd-schemas
    touch .venv/.rss_installed
  fi
  log "node + codex (shared)"
  export NVM_DIR=$S/nvm; mkdir -p $NVM_DIR
  [ -s $NVM_DIR/nvm.sh ] || (curl -fsSL https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | NVM_DIR=$NVM_DIR PROFILE=/dev/null bash >/dev/null)
  . $NVM_DIR/nvm.sh
  nvm ls 22.23.4 >/dev/null 2>&1 || nvm install -b 22.23.4 >/dev/null
  nvm alias default 22.23.4 >/dev/null; nvm use 22.23.4 >/dev/null
  command -v codex >/dev/null || npm install -g @openai/codex@0.166.0 >/dev/null 2>&1
  echo "node $(node --version) codex $(codex --version 2>&1 | tail -1)"
fi

log "this host's tree ($H)"
ln -sfn $S/robosimstudio $HD/robosimstudio
ln -sfn /root/autodl-tmp/isaac $HD/isaac            # reused read-only; nothing is written into it
[ -e $HD/rss_real2sim_pipeline ] || ln -sfn $S/rss_real2sim_pipeline $HD/rss_real2sim_pipeline
[ -e ~/rss ] && [ ! -L ~/rss ] && { echo "~/rss exists and is not a link: refusing"; exit 1; }
ln -sfn $HD ~/rss
ln -sfn $S/nvm ~/.nvm
for c in .cache .nv; do
  src=$HOME/$c; dst=$HD/${c#.}
  [ -L $src ] || { [ -d $src ] && cp -a $src/. $dst/ 2>/dev/null; rm -rf $src; ln -s $dst $src; }
done
mkdir -p ~/.local/bin
log "check"
~/rss/robosimstudio/.venv/bin/python -c "import robosimstudio, newton, warp as wp; wp.init(); print('rss', robosimstudio.__version__, 'newton', newton.__version__, 'cuda devices', wp.get_cuda_device_count())"
~/rss/robosimstudio/.venv/bin/python -c "import superdex, ovrtx; print('superdex ok, ovrtx ok')"
~/rss/isaac/bin/python -c "import importlib.metadata as m; print('isaacsim', m.version('isaacsim'))"
echo "SETUP_DONE $H"

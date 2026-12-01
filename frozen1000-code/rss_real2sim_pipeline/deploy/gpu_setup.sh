#!/bin/bash
# AutoDL RTX hosts: RoboSimStudio (RTX path tracer + SuperDex) and Isaac Sim 6.2.
#
# Storage rule: everything persistent lives on the region's shared disk, /root/autodl-fs/rss.
# autodl-fs is fast for big files (~100 MB/s) and very slow for many small ones (~18 ms per write),
# so environments are kept there as single tar files and unpacked onto each host's local disk
# (/root/autodl-tmp/rss) as a disposable runtime cache -- rebuildable from the tars at any time.
#
#   /root/autodl-fs/rss/envs/rss.tar       robosimstudio checkout + .venv + uv's python
#   /root/autodl-fs/ego-gpu/isaac.tar      Isaac Sim 6.2 venv, built by EgoInfinity (read only)
#   /root/autodl-tmp/rss/...               unpacked runtime copies (cache)
#   /root/autodl-tmp/isaac                 unpacked Isaac (its venv expects this exact path)
#
#   gpu_setup.sh            first host: build rss env, archive it; any host: unpack what is missing, verify
set -uo pipefail
FS=/root/autodl-fs/rss
LOCAL=/root/autodl-tmp/rss
RSS_REV=${RSS_REV:-d474a18}
ISAAC_TAR=/root/autodl-fs/ego-gpu/isaac.tar
mkdir -p $FS/envs $FS/logs $LOCAL
export UV_CACHE_DIR=$LOCAL/.cache/uv UV_PYTHON_INSTALL_DIR=$LOCAL/.uv-python HF_HOME=$LOCAL/.cache/hf
export PLAYWRIGHT_BROWSERS_PATH=$LOCAL/.cache/ms-playwright OMNI_KIT_ACCEPT_EULA=YES
export PATH=$HOME/.local/bin:/root/miniconda3/bin:$PATH UV_CONCURRENT_DOWNLOADS=32
# AutoDL's academic proxy for github / pypi.org / nvidia.
[ -f /etc/network_turbo ] && . /etc/network_turbo >/dev/null 2>&1
# Python builds from GitHub crawl through the proxy (~10 KB/s); npmmirror serves the same builds at ~15 MB/s.
export UV_PYTHON_INSTALL_MIRROR=https://registry.npmmirror.com/-/binary/python-build-standalone
# PyPI: the proxy shares ~250 KB/s across all downloads; Tsinghua's mirror and NVIDIA's index give ~16 MB/s direct.
DIRECT=registry.npmmirror.com,pypi.tuna.tsinghua.edu.cn,pypi.nvidia.com,.nvidia.com,.cloudfront.net
export no_proxy="${no_proxy:+$no_proxy,}$DIRECT" NO_PROXY="${NO_PROXY:+$NO_PROXY,}$DIRECT"
TUNA=https://pypi.tuna.tsinghua.edu.cn
trap 'echo "SETUP_FAILED at line $LINENO"' ERR
set -e
step() { echo; echo "=== $(date -Is) $*"; }

step uv
command -v uv >/dev/null || /root/miniconda3/bin/pip install -q uv
uv --version

step isaac
if [ ! -f /root/autodl-tmp/isaac/.unpacked ]; then
  rm -rf /root/autodl-tmp/isaac
  tar -xf $ISAAC_TAR -C /root/autodl-tmp
  touch /root/autodl-tmp/isaac/.unpacked
fi
/root/autodl-tmp/isaac/bin/python -c "import isaacsim, importlib.metadata as m; print('isaacsim', m.version('isaacsim'))"

step robosimstudio
if [ ! -f $LOCAL/robosimstudio/.venv/.rss_installed ] && [ -f $FS/envs/rss.tar ]; then
  tar -xf $FS/envs/rss.tar -C $LOCAL          # another host already built it
fi
if [ ! -f $LOCAL/robosimstudio/.venv/.rss_installed ]; then
  cd $LOCAL
  [ -d robosimstudio/.git ] || git clone https://github.com/robosimstudio/robosimstudio.git
  cd robosimstudio && git fetch -q origin && git checkout -q "$RSS_REV"
  uv python install 3.12
  # Same files, fetched from Tsinghua where it has them (identical paths, see mirror_lock.py); uv still checks
  # every wheel against the lock's sha256. The lock is restored right after, so the checkout stays clean.
  # Wheels the mirror lacks, carried in from the laptop (rss/wheels), served on loopback for uv.
  mkdir -p $LOCAL/wheels
  (cd $LOCAL/wheels && exec /root/miniconda3/bin/python -m http.server 8765 --bind 127.0.0.1 >/dev/null 2>&1) &
  WHEELS_PID=$!
  export no_proxy="$no_proxy,127.0.0.1" NO_PROXY="$NO_PROXY,127.0.0.1"
  /root/miniconda3/bin/python -I $(dirname "$0")/mirror_lock.py uv.lock $TUNA --local $LOCAL/wheels http://127.0.0.1:8765
  uv sync --frozen --python 3.12 --extra superdex --group media
  git checkout -q uv.lock
  kill $WHEELS_PID 2>/dev/null || true
  uv pip install --index-url $TUNA/simple usd-core newton-usd-schemas
  touch .venv/.rss_installed
  step archive rss env to autodl-fs
  tar -cf $FS/envs/rss.tar.part -C $LOCAL robosimstudio .uv-python && mv $FS/envs/rss.tar.part $FS/envs/rss.tar
  ls -la $FS/envs/rss.tar
fi
cd $LOCAL/robosimstudio && git log --oneline -1
.venv/bin/python -c "import robosimstudio, newton, warp as wp; wp.init(); print('rss', robosimstudio.__version__, 'newton', newton.__version__, 'cuda devices', wp.get_cuda_device_count())"
.venv/bin/python -c "import superdex; print('superdex ok')"
.venv/bin/python -c "import ovrtx; print('ovrtx ok')"

step per-host system packages
# The Vulkan loader: AutoDL's image ships NVIDIA's Vulkan driver but not libvulkan1, so the RTX renderer
# (ovrtx) and Isaac's RTX both fail with ERROR_INCOMPATIBLE_DRIVER without it. Per container (apt).
if ! ldconfig -p | grep -q "libvulkan.so.1 "; then
  DEBIAN_FRONTEND=noninteractive apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libvulkan1 vulkan-tools >/dev/null
fi
XDG_RUNTIME_DIR=/tmp vulkaninfo --summary 2>/dev/null | grep -m1 "deviceName" || { echo "vulkan: no device"; false; }

# No browser: playwright/chromium is only used by RoboSimStudio's demo-video recorder (scripts/recording),
# not by the live page or ./ctl, and AutoDL's proxy breaks its download (self-signed cert).

step disk
df -h /root/autodl-tmp / | tail -n +2
echo "SETUP_DONE"

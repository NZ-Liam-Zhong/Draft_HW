#!/bin/bash
# Shader-cache test: first-picture time of a fresh page, normal renderer (root-owned cache) vs shadow renderer with a
# writable cache copy, two fresh pages each, one after the other. No production files touched.
SC=/home/rss/tmp/embtest_scene/GX011224/scene.py; B=/home/rss/tmp/cachetest; rm -rf $B; mkdir -p $B
cd /home/rss/rss/robosimstudio; PY=/home/rss/rss/robosimstudio/.venv/bin/python
SH=/home/rss/tmp/ovrtx_shadowc/ovrtx/bin/cache
one(){ # name pythonpath
  export CUDA_VISIBLE_DEVICES=2 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 OMP_NUM_THREADS=4 PYTHONPATH=$2
  mkdir -p $B/$1
  $PY -m robosimstudio_real2sim_agent.ctl --run-dir $B/$1 up --port 8192 --scene $SC --no-watch > $B/$1.up 2>&1
  P=$(pgrep -f "[s]erve --port 8192 "); c0=$(awk '{print $14+$15}' /proc/$P/stat)
  t0=$(date +%s.%N); $PY -m robosimstudio_real2sim_agent.ctl --run-dir $B/$1 status --wait > /dev/null 2>&1
  $PY -m robosimstudio_real2sim_agent.ctl --run-dir $B/$1 snapshot > $B/$1.snap 2>&1
  until $PY -m robosimstudio_real2sim_agent.ctl --run-dir $B/$1 status 2>/dev/null | grep -q "^busy: *$\|^busy: none\|^busy: idle" || [ $(( $(date +%s) - ${t0%.*} )) -gt 900 ]; do
    grep -q "^error" $B/$1.snap || break; $PY -m robosimstudio_real2sim_agent.ctl --run-dir $B/$1 status --wait > /dev/null 2>&1; $PY -m robosimstudio_real2sim_agent.ctl --run-dir $B/$1 snapshot > $B/$1.snap 2>&1; done
  t1=$(date +%s.%N); c1=$(awk '{print $14+$15}' /proc/$P/stat)
  python3 -c "print('$1: first picture %.0f s, page CPU %.0f core-seconds' % ($t1-$t0, ($c1-$c0)/100))"
  grep -m1 "^error\|^path\|png" $B/$1.snap | cut -c1-120
  $PY -m robosimstudio_real2sim_agent.ctl --run-dir $B/$1 quit > /dev/null 2>&1; sleep 5
}
one N1 /home/rss/rss/robosimstudio
one N2 /home/rss/rss/robosimstudio
one C1 /home/rss/tmp/ovrtx_shadowc:/home/rss/rss/robosimstudio
echo "shadow cache files written by C1: $(find $SH -newer $SH/.marker -type f | wc -l)"
one C2 /home/rss/tmp/ovrtx_shadowc:/home/rss/rss/robosimstudio
echo "shadow cache files written after C2: $(find $SH -newer $SH/.marker -type f | wc -l)"

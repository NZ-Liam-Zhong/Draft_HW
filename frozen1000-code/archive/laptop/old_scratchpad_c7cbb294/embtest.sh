#!/bin/bash
# A/B test: normal page vs page with the renderer's thread pools capped (shadow ovrtx). No production files touched.
SC=/home/rss/tmp/embtest_scene/GX011224/scene.py
B=/home/rss/tmp/embtest; rm -rf $B; mkdir -p $B
cd /home/rss/rss/robosimstudio
PY=/home/rss/rss/robosimstudio/.venv/bin/python
ctl(){ v=$1; shift; env $(cat $B/$v.env) $PY -m robosimstudio_real2sim_agent.ctl --run-dir $B/$v "$@"; }
echo "CUDA_VISIBLE_DEVICES=2 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 OMP_NUM_THREADS=4 PYTHONPATH=/home/rss/rss/robosimstudio" > $B/A.env
echo "CUDA_VISIBLE_DEVICES=2 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 OMP_NUM_THREADS=4 PYTHONPATH=/home/rss/tmp/ovrtx_shadow4:/home/rss/rss/robosimstudio" > $B/B.env
mkdir -p $B/A $B/B
ctl A up --port 8190 --scene $SC --no-watch > $B/A.up 2>&1 &
ctl B up --port 8191 --scene $SC --no-watch > $B/B.up 2>&1 &
wait
pid(){ pgrep -f "[s]erve --port $1 "; }
PA=$(pid 8190); PB=$(pid 8191); echo "pages A=$PA B=$PB"; for v in A B; do ctl $v snapshot > $B/$v.warm.out 2>&1 & done; wait; tail -2 $B/A.warm.out
grep -q shadow4 /proc/$PB/maps && echo "B loaded the shadow renderer" || echo "B did NOT load shadow (check)"; grep -c ovrtx /proc/$PA/maps | sed "s/^/A ovrtx maps: /"
snap(){ for t in /proc/$1/task/*; do c=$(sed 's/[0-9]*$//;s/ /_/g' $t/comm 2>/dev/null) && s=$(awk '{print $14+$15}' $t/stat 2>/dev/null) && echo "$(basename $t) $c $s"; done | sort; }
measure(){ # label secs-or-cmd
  for v in A B; do p=$([ $v = A ] && echo $PA || echo $PB); snap $p > $B/$v.s1; date +%s.%N > $B/$v.t1; done
  if [ "$2" = idle ]; then sleep 60; for v in A B; do date +%s.%N > $B/$v.t2; done
  else for v in A B; do ( shift_cmd="${@:2}"; ctl $v $shift_cmd > $B/$v.$1.out 2>&1; date +%s.%N > $B/$v.t2 ) & done; wait; fi
  for v in A B; do p=$([ $v = A ] && echo $PA || echo $PB); snap $p > $B/$v.s2
    el=$(python3 -c "print(float(open('$B/$v.t2').read())-float(open('$B/$v.t1').read()))")
    join $B/$v.s1 $B/$v.s2 | awk -v el=$el -v v=$v -v lab=$1 '{d=$5-$3; c[$2]+=d; tot+=d} END{printf "%-9s %s wall=%6.1fs total=%5.1f cores |", lab, v, el, tot/100/el; for(k in c) if(c[k]/100/el>0.3) printf " %s=%.1f", k, c[k]/100/el; print ""}'
  done
}
for v in A B; do p=$([ $v = A ] && echo $PA || echo $PB); echo "$v threads: $(for t in /proc/$p/task/*; do sed 's/[0-9]*$//' $t/comm; done | sort | uniq -c | sort -rn | head -4 | tr -s ' ' | tr '\n' ';')"; done
measure idle idle
measure run run 300
measure snapshot snapshot
measure snap2 snapshot
measure reset reset
for v in A B; do tail -3 $B/$v.run.out; ctl $v quit >/dev/null 2>&1; done
echo DONE

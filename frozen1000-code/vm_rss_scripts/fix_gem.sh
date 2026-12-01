#!/bin/bash
# VM2: stop the Gemini Level 1 stream, install the patched runner + fixed toolkit, clear stale caches, restart Gemini.
cd ~/rss
GEM=$(cat l1_gem.txt)
for p in $(pgrep -f "dqq.py l1_gem.txt"); do kill $p; done
for p in $(pgrep -u $USER -f "python|node|gemini"); do
  c=$(readlink /proc/$p/cwd 2>/dev/null); a=$(tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null)
  for s in $GEM; do case "$c $a" in *"$s"__level1*|*"dq.py $s "*) kill $p 2>/dev/null;; esac; done
done
sleep 3
cp rss_real2sim_pipeline/runner/runner.py rss_real2sim_pipeline/runner/runner.py.bak_gemshell
cp /tmp/runner.py rss_real2sim_pipeline/runner/runner.py.new && mv rss_real2sim_pipeline/runner/runner.py.new rss_real2sim_pipeline/runner/runner.py
for f in doab_eval.py level1.py measure_start.py twin_info.py; do cp /tmp/tk/$f isaac_doab/$f.new && mv isaac_doab/$f.new isaac_doab/$f; done
find ~/rss/robosimstudio/examples/live/twins ~/rss/doab_scenes -name twin_info.json -delete 2>/dev/null
for s in $GEM; do rm -rf doab_level1/$s robosimstudio/examples/live/twins/${s}__level1; done
(setsid nohup ~/rss/robosimstudio/.venv/bin/python dqq.py l1_gem.txt --agent gemini --slots 4 --port-base 8321 --minutes 30 --level level1 > dqq_l1_gem.log 2>&1 < /dev/null &)
sleep 3; head -3 dqq_l1_gem.log; grep -c "isaac_doab'}" rss_real2sim_pipeline/runner/runner.py

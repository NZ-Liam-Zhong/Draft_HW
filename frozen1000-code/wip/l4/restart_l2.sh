#!/bin/bash
cd ~/rss
for p in $(pgrep -f "dqq.py l2_"); do kill $p; done
L=$(cat l2_k1.txt)
for p in $(pgrep -u $USER -f "python|node|claude"); do
  c=$(readlink /proc/$p/cwd 2>/dev/null); a=$(tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null)
  case "$c $a" in *__level2*|*"--level level2"*) kill $p 2>/dev/null;; esac
done
sleep 3
for s in $L; do rm -rf doab_level2/$s robosimstudio/examples/live/twins/${s}__level2; done
rm -f watch_state_VM1.json.l2
(setsid nohup ~/rss/robosimstudio/.venv/bin/python dqq.py l2_k1.txt --keys ~/.claude-rss/k1.env --slots 6 --port-base 8401 --minutes 60 --level level2 > dqq_l2_k1.log 2>&1 < /dev/null &)
sleep 3; head -2 dqq_l2_k1.log; grep -c "palm is kinematic" prompt_level2.md

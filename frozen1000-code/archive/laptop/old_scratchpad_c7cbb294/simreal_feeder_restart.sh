#!/bin/bash
# wait until the 3 sim-vs-real scenes have started on D (results dirs exist), then restart D's feeder (at most 2 h)
end=$(( $(date +%s) + 7200 ))
until [ $(ssh -n -o BatchMode=yes rss-d-u 'ls -d ~/rss/results/simreal__*__codex 2>/dev/null | wc -l' 2>/dev/null | grep -v setlocale | tail -1) -ge 3 ] || [ $(date +%s) -gt $end ]; do sleep 60; done
ssh -n -o BatchMode=yes rss-d-u 'pgrep -f "[f]eeder.py --round" >/dev/null || { cd ~/rss/rss_real2sim_pipeline/runner && setsid nohup ~/rss/robosimstudio/.venv/bin/python -u feeder.py --round 1 --material rigid,granular,flexible --weights 2,1,1 --ready 6 >> ~/rss/runner/feeder.out 2>&1 < /dev/null & sleep 3; pgrep -fc "[f]eeder.py --round"; }' 2>&1 | grep -v setlocale
echo "$(date +%T) feeder restarted after sim-vs-real scenes started"

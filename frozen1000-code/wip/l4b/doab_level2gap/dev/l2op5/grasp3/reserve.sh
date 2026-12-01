#!/bin/bash
M=~/rss/doab_level2gap/NO_GAP_FIXER_RESERVED
echo "Level 2 gave this VM to fixes (coordinator, user decision 2026-11-14 ~00:15Z). Do not start batch_gap workers here until removed." > $M
crontab -l 2>/dev/null | grep -i "gap\|restart" | head -3
for p in $(pgrep -f "^\S*python\S* \S*isaac_doab/level2gap/batch_gap\.py run"); do kill $p && echo "stopped worker $p"; done
sleep 2
echo "workers=$(pgrep -fc "^\S*python\S* \S*isaac_doab/level2gap/batch_gap\.py run") running_ops=$(pgrep -fc "^\S*python\S* \S*isaac_doab/level2gap/run_gap\.py ")"
ls $M

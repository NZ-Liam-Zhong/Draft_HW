#!/bin/bash
# New g2-standard-32 clone: 8 Isaac slots of 4 cores, and a clean slate (the clone copied VM2's run folders).
cd ~/rss
sed -i 's/N=${DOAB_ISAAC_SLOTS:-4}/N=${DOAB_ISAAC_SLOTS:-8}/' install_isaac_slots.sh && bash install_isaac_slots.sh | tail -1
grep -o 'DOAB_ISAAC_SLOTS:-[0-9]*' isaac/bin/python
for p in $(pgrep -f "dqq.py|dq.py|watch.py"); do kill $p 2>/dev/null; done
mkdir -p old_clone && mv doab_level1 doab_level2 doab_bucket dqq_*.log watch_state_*.json dq_logs old_clone/ 2>/dev/null
rm -rf robosimstudio/examples/live/twins/*__level1 robosimstudio/examples/live/twins/*__level2 /tmp/isaac_slot_* 2>/dev/null
echo "$(hostname): $(nproc) cores, $(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader), keys $(ls ~/.claude-rss | tr '\n' ' ')"

#!/bin/bash
# Laptop loop: E's Claude results -> NAS (passing = scene main folder). Stop: touch .../scratchpad/feed_e/STOP_PULL
cd /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/feed_e
exec /home/test/rss_real2sim_pipeline/r3d/.venv/bin/python -I -u pull_e_main.py --host rss-e-u --nas-out /mnt/nas/Finished_Scenes/rss --scratch /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/pullE --watch 300

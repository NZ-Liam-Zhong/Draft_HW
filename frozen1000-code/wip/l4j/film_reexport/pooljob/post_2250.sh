#!/bin/bash
# 22:50Z after 77febf09 rebase: build toolkit LATEST, repost queued stale film jobs, then post remaining selfcoll (rods p0 first).
cd ~/rss/film_reexport || exit 1
bash pooljob/bump_tk.sh --build && bash pooljob/post_selfcoll.sh
echo "FINISHED $(date -u +%TZ)"

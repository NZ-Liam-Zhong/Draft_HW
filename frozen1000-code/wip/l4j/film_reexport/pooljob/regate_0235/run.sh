#!/bin/bash
cd ~/rss/film_reexport; until grep -q DONE pooljob/bump_0220/out; do sleep 30; done
cat pooljob/regate_0235/sids.txt | bash pooljob/film_queue.sh -p 5 livefull -
date -u +%FT%TZ POSTED

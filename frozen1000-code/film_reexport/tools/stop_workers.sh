#!/bin/bash
# stop the staged re-export workers and their children on this VM (by process tree, not by pattern on this shell)
for p in $(pgrep -f "tools/fr_worker.sh|tools/fr_scene.sh|tools/fr_one.sh"); do [ $p != $$ ] && [ $p != $PPID ] && pkill -TERM -P $p 2>/dev/null; done
for p in $(pgrep -f "tools/fr_worker.sh|tools/fr_scene.sh|tools/fr_one.sh"); do [ $p != $$ ] && [ $p != $PPID ] && kill $p 2>/dev/null; done
for p in $(pgrep -f "film_reexport/(src|out)/"); do [ $p != $$ ] && [ $p != $PPID ] && kill $p 2>/dev/null; done
sleep 2; pgrep -fa "film_reexport/(src|out)/|tools/fr_" | grep -v stop_workers | cut -c1-100

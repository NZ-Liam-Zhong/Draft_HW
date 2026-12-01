#!/bin/bash
# L2g: run5 (edge_pinch diagnostics) after run4 finished; run5 itself waits for the caps / HOLD
D=~/rss/doab_level2gap/dev/fea70
until grep -q G1DONE $D/g1h.log 2>/dev/null; do sleep 60; done
bash $D/run5.sh

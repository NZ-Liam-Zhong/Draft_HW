#!/bin/bash
D=~/rss/doab_level2gap/dev/fea70
until grep -q G1DONE $D/g1i.log 2>/dev/null; do sleep 60; done
bash $D/run6.sh

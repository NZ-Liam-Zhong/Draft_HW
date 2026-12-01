#!/bin/bash
# D/C side: give a clip claimed for E back (budget stop): job.json.on_E -> job.json.hold (the top-up loop releases it).
s=$1; S=~/rss/sources/$s
[ -e $S/job.json.on_E ] && [ ! -e $S/job.json ] && [ ! -e $S/job.json.hold ] && mv -n $S/job.json.on_E $S/job.json.hold && echo returned || echo "skip"

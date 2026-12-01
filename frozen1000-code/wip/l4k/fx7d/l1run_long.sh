#!/bin/bash
# l1run.sh DOABDIR BUNDLE TWIN GOAL OUT : standalone level1
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
mkdir -p "$5"
timeout 10800 ~/rss/isaac/bin/python $1/level1.py --bundle "$2" --twin "$3" --goal "$4" --out "$5" > "$5.log" 2>&1
echo "rc=$?" >> "$5.log"

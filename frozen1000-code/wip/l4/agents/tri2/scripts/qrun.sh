#!/bin/bash
# qrun.sh <base> <goal> <out> [twin] [bundle] [toolkit_dir]
TWIN=${4:-twin} BUNDLE=${5:-isaac} exec ~/rss/agents/tri2/scripts/l1run.sh $1 $2 $3 ${6:-$HOME/rss/isaac_doab}

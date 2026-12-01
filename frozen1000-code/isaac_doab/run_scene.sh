#!/bin/bash
# run_scene.sh <scene_dir> [goal.json]: measure_start (and level1 when a goal is given) with Isaac's python.
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
cd "$1" || exit 1
mkdir -p doab; rm -f doab/done
PY=~/rss/isaac/bin/python
$PY ~/rss/isaac_doab/measure_start.py --bundle isaac --twin twin --out doab > doab/start.log 2>&1 || true
if [ -n "$2" ]; then $PY ~/rss/isaac_doab/level1.py --bundle isaac --twin twin --goal "$2" --out doab > doab/l1.log 2>&1 || true; fi
echo DONE > doab/done

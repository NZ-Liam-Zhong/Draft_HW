#!/bin/bash
# exp.sh PIPEDIR TWIN OUT : export like film_reexport/tools/fr_one.sh:196 (settle 100)
mkdir -p $(dirname $3); cd ~/rss/robosimstudio
PYTHONPATH=$1:$HOME/rss/film_reexport/tools/hooks:$HOME/rss/robosimstudio timeout 10800 .venv/bin/python -m rss_isaac_export $2 --out $3 --settle 100 > $3.log 2>&1
echo "rc=$?" >> $3.log

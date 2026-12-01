#!/bin/bash
# push the local working copies to host C's local disk, /opt/rss/stage5 (code only; never ~/rss/dev: the shared
# AutoDL disk has a hard file-count limit)
cd /home/test
ssh -n -o BatchMode=yes rss-c 'mkdir -p /opt/rss/stage5' 2>&1 | grep -v setlocale
rsync -a --exclude .venv --exclude .git --exclude __pycache__ --exclude 'examples' --exclude assets robosimstudio/ rss-c:/opt/rss/stage5/robosimstudio/ 2>&1 | grep -v setlocale
rsync -a --delete --exclude __pycache__ dev/stage5/rss_isaac_export/ rss-c:/opt/rss/stage5/rss_isaac_export/ 2>&1 | grep -v setlocale
rsync -a --delete --exclude __pycache__ dev/stage5/rss_mechanisms/ rss-c:/opt/rss/stage5/rss_mechanisms/ 2>&1 | grep -v setlocale
rsync -a --exclude __pycache__ --exclude '*.json' --exclude results --exclude rss_base --exclude proto --exclude rss_isaac_export --exclude rss_mechanisms dev/stage5/ rss-c:/opt/rss/stage5/ 2>&1 | grep -v setlocale
true

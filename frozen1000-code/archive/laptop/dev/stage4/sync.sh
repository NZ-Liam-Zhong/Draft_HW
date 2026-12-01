#!/bin/bash
# push the local working copies to the host's ~/rss/dev/stage4 (code only; examples are seeded there)
cd /home/test
rsync -a --exclude .venv --exclude .git --exclude __pycache__ --exclude 'examples' --exclude assets robosimstudio/ rss-c:rss/dev/stage4/robosimstudio/ 2>&1 | grep -v setlocale
rsync -a --delete --exclude __pycache__ dev/stage1/rss_isaac_export/ rss-c:rss/dev/stage4/rss_isaac_export/ 2>&1 | grep -v setlocale
rsync -a --delete --exclude __pycache__ dev/rss_mechanisms/ rss-c:rss/dev/stage4/rss_mechanisms/ 2>&1 | grep -v setlocale
rsync -a --exclude __pycache__ --exclude '*.json' --exclude results dev/stage4/ rss-c:rss/dev/stage4/ 2>&1 | grep -v setlocale
true

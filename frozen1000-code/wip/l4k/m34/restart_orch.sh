#!/bin/bash
# restart the m34 orchestrator (v3) on this VM: kill by exact command line only (v2 or v3, plain or re-exec'd form;
# never matches this script's own line), redeploy from the bucket, start, record the pid
cd ~/rss/m34
V=$HOME/rss/robosimstudio/.venv/bin/python
for p in $(pgrep -u "$USER" python); do
  c="$(tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null)"
  case "$c" in
    "$V m34_orch2.py "|"$V m34_orch3.py "|"$V $HOME/rss/m34/m34_orch3.py ") kill $p && echo "killed $p ($c)";;
  esac
done
gsutil -q cp gs://rss-frozen1000-sync/to_gcp/m34_src/m34_orch3.py m34_orch3.py.new && mv m34_orch3.py.new m34_orch3.py
setsid nohup $V m34_orch3.py > orch3.out 2>&1 < /dev/null &
echo $! > orch.pid; echo "started $(cat orch.pid)"

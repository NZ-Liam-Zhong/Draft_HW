#!/bin/bash
# Run as root on an AutoDL container (H = D): the unprivileged user `rss` that runs the RSS batch, Codex included
# (Codex's own sandbox cannot start here). It can write only this host's RSS tree, the twins/run folders and the
# queue folder; everything else on the shared disk (EgoInfinity, fixloop, other projects) stays root-owned.
set -euo pipefail
H=$1
A=/autodl-fs/data/rss; HD=$A/hosts/$H; S=$A/shared; LIVE=$S/robosimstudio/examples/live
id rss >/dev/null 2>&1 || useradd -m -d /home/rss -s /bin/bash rss
chmod o+x /root                      # traverse only (no listing): reach /root/autodl-tmp/isaac, read-only
mkdir -p $LIVE/twins $LIVE/run $HD/agent-home/{cache,nv,ov,omniverse,codex-rss} $HD/results_quarantine
chown -R rss:rss $HD $LIVE/twins $LIVE/run $S/rss_real2sim_pipeline/queue
# the rss user's home: links to this host's tree and the shared node install
U=/home/rss
ln -sfn $HD $U/rss
ln -sfn $S/nvm $U/.nvm
mkdir -p $U/.local/share
for pair in .cache:cache .nv:nv .local/share/ov:ov .nvidia-omniverse:omniverse .codex-rss:codex-rss; do
  src=$U/${pair%%:*}; dst=$HD/agent-home/${pair##*:}
  [ -L $src ] || { rm -rf $src; ln -s $dst $src; }
done
# its own copy of the Codex logins (root's stay root-only)
for k in /root/.codex-rss/k*; do
  n=$(basename $k); mkdir -p $HD/agent-home/codex-rss/$n
  cp $k/auth.json $HD/agent-home/codex-rss/$n/ 2>/dev/null || true
  cp $k/config.toml $HD/agent-home/codex-rss/$n/ 2>/dev/null || true
done
mkdir -p $U/.codex && cp /root/.codex/config.toml $U/.codex/ 2>/dev/null || true
# the laptop's key may log in as rss too (pushes then land owned by rss)
mkdir -p $U/.ssh && grep "rss-batch@laptop" /root/.ssh/authorized_keys > $U/.ssh/authorized_keys
chown -R rss:rss $U $HD/agent-home
chmod 700 $U/.ssh $HD/agent-home/codex-rss $HD/agent-home/codex-rss/*; chmod 600 $U/.ssh/authorized_keys
chmod 600 $HD/agent-home/codex-rss/*/auth.json 2>/dev/null || true
echo "--- boundary checks (as rss)"
chk() { if runuser -u rss -- bash -c "$2" >/dev/null 2>&1; then echo "$1: ALLOWED"; else echo "$1: denied"; fi; }
chk "write own results"        "touch $HD/results/.w && rm $HD/results/.w"
chk "write twins"              "touch $LIVE/twins/.w && rm $LIVE/twins/.w"
chk "write fixloop"            "touch /autodl-fs/data/fixloop/.rss_w"
chk "write autodl-tmp/isaac"   "touch /root/autodl-tmp/isaac/.rss_w"
chk "write shared venv"        "touch $S/robosimstudio/.venv/.rss_w"
chk "read root codex logins"   "cat /root/.codex-rss/k1/auth.json"
chk "list /root"               "ls /root"
chk "read EgoInfinity"         "ls /autodl-fs/data/EgoInfinity"
chk "run isaac python"         "/root/autodl-tmp/isaac/bin/python -c 'import sys'"
chk "run rss python"           "$S/robosimstudio/.venv/bin/python -c 'import robosimstudio'"
rm -f /autodl-fs/data/fixloop/.rss_w /root/autodl-tmp/isaac/.rss_w $S/robosimstudio/.venv/.rss_w 2>/dev/null || true
echo "AGENT_USER_DONE"

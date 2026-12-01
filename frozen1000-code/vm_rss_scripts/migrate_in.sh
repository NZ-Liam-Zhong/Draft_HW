#!/bin/bash
# migrate_in.sh LEVEL MINUTES SCENE...: fetch migrated folders and resume their sessions here (keys alternate k1/k2).
L=$1; M=$2; shift 2; cd ~/rss
for s in "$@"; do gcloud storage cp -q gs://rss-frozen1000-sync/migrate/mig_${s}_$L.tgz /tmp/ && tar xzf /tmp/mig_${s}_$L.tgz -C ~/rss && rm -f doab_$L/$s/result.json && echo $s; done > mig_${L}_$$.txt
(setsid nohup ~/rss/robosimstudio/.venv/bin/python dqq.py mig_${L}_$$.txt --keys ~/.claude-rss/k1.env,~/.claude-rss/k2.env --slots 8 --port-base $((8500 + RANDOM % 300)) --minutes $M --level $L > dqq_mig_${L}_$$.log 2>&1 < /dev/null &)
sleep 3; cat dqq_mig_${L}_$$.log

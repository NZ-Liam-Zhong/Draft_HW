#!/bin/bash
# e_goals.sh KEYNAME SCENE... : L1-agent goal authoring (fixer 1's e_agent.py, read-only use) on fixer2's converted packages
K=$1; shift
for s in "$@"; do
  P=~/rss/fixes2/E/$s/staged
  [ -f $P/requalify.json ] || echo '{"candidates": "none (fixer2 E-triage: converted package, no scripted goal)"}' > $P/requalify.json
  rm -rf $P/doability
  (cd ~/rss/fixes && python3 e_agent.py ~/.claude-rss/$K $P) >> ~/rss/fixes2/E/goals_$K.log 2>&1
  echo "$s $(cat $P/doability/agent_result.json 2>/dev/null | tr -d '\n')" >> ~/rss/fixes2/E/goals.log
done

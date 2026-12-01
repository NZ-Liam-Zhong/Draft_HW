#!/bin/bash
# Health pass for the AutoDL batch (container D) + laptop-side tunnel, dispatcher, delivery.
echo "######## D"
ssh -o BatchMode=yes -o ConnectTimeout=20 rss-d 'bash ~/rss/runner/health.sh 2>/dev/null | grep -vE "^  in progress|^gpu"; ~/rss/robosimstudio/.venv/bin/python ~/rss/trial/tally.py 2>/dev/null | head -4; echo "runner errors: $(grep -c "runner error" ~/rss/runner/batch.out) | api errors in agent logs: $(grep -l "\"type\":\"error\"" ~/rss/runner/logs/*/agent.jsonl 2>/dev/null | wc -l) | GPU: $(nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader | tr "\n" " ")"; awk -v t="$(date -d "-30 min" +%FT%T)" "\$1 > t" ~/rss/runner/batch.out | grep -vE "build with" | cut -c1-160 | tail -8' 2>&1 | grep -v setlocale || echo "D UNREACHABLE"
P=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/proxy
echo "######## tunnel: proxy $(pgrep -fc '[c]onnect_proxy.py') ssh-tunnels $(ps -eo args | grep -c '^ssh -i /home/test/.ssh/rss_autodl .*-R 18888') drops(last 30m) $(awk -v t="$(date -d '-30 min' +%T)" '$1 > t' $P/tunnels.log | grep -c dropped)"
ssh -o BatchMode=yes rss-d 'curl -s -o /dev/null -w "D->openai via tunnel: %{http_code}\n" -x http://127.0.0.1:18888 -m 15 https://api.openai.com/v1/models' 2>&1 | grep -v setlocale
D=/home/test/rss_real2sim_pipeline/runner/dispatch_autodl.log
echo "######## dispatcher alive $(ps -eo args | grep -c '^python3 -u dispatch.py') pushes ok $(grep -c 'push .*: ok' $D) failed $(grep -c FAILED $D)"; tail -1 $D | cut -c1-120
echo "######## delivery alive $(ps -eo args | grep -c 'pull_results.py --host rss-d') | NAS scenes $(ls /mnt/nas/Finished_Scenes/rss | grep -vc '^_')"

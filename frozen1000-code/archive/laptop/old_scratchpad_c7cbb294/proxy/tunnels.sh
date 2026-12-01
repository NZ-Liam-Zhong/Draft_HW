#!/bin/bash
# Keep the OpenAI proxy and one reverse tunnel per AutoDL container alive (laptop side).
P=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/proxy
keep_tunnel() {  # $1 port $2 user@host $3 label
  while true; do
    ssh -i ~/.ssh/rss_autodl -o IdentitiesOnly=yes -o ControlMaster=no -o ControlPath=none -o BatchMode=yes -o ExitOnForwardFailure=yes \
        -o ServerAliveInterval=20 -o ServerAliveCountMax=3 -N -R 18888:127.0.0.1:18888 -p $1 $2
    echo "$(date +%T) tunnel $3 dropped (exit $?); reconnecting in 10 s"; sleep 10
  done
}
keep_proxy() {
  while true; do python3 -I $P/connect_proxy.py 18888; echo "$(date +%T) proxy exited ($?); restarting"; sleep 3; done
}
pgrep -f "[c]onnect_proxy.py 18888" >/dev/null || keep_proxy &
keep_tunnel 52390 root@connect.westb.seetacloud.com D &
keep_tunnel 47070 root@connect.westc.seetacloud.com C &
wait

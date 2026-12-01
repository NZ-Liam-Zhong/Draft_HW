#!/bin/bash
# Reverse tunnel: E's 127.0.0.1:18898 -> laptop 127.0.0.1:18898 (the Anthropic-only proxy), kept alive.
while true; do
  ssh -i ~/.ssh/rss_autodl -o IdentitiesOnly=yes -o ControlMaster=no -o ControlPath=none -o BatchMode=yes -o ExitOnForwardFailure=yes \
      -o ServerAliveInterval=20 -o ServerAliveCountMax=3 -N -R 18898:127.0.0.1:18898 -p 14962 root@connect.weste.seetacloud.com
  echo "$(date +%T) tunnel E:18898 dropped (exit $?); reconnecting in 10 s"; sleep 10
done

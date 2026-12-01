#!/bin/bash
# tunnels_multi.sh <ssh port> <user@host> <label> : 4 reverse tunnels (18891-18894 on the host) to the laptop proxy;
# the host's balancer.py listens on 18888 and spreads the agents' connections over them (2026-11-06).
keep() {
  while true; do
    ssh -i ~/.ssh/rss_autodl -o IdentitiesOnly=yes -o ControlMaster=no -o ControlPath=none -o BatchMode=yes -o ExitOnForwardFailure=yes \
        -o ServerAliveInterval=20 -o ServerAliveCountMax=3 -N -R $4:127.0.0.1:18888 -p $1 $2
    echo "$(date +%T) tunnel $3:$4 dropped (exit $?); reconnecting in 10 s"; sleep 10
  done
}
for q in 18891 18892 18893 18894; do keep $1 $2 $3 $q & done
wait

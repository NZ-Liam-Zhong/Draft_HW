#!/bin/bash
# Anthropic-only CONNECT proxy on laptop 127.0.0.1:18898 (api.anthropic.com only), kept alive.
D=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/proxy_claude
while true; do python3 -I $D/claude_proxy.py 18898; echo "$(date +%T) claude proxy exited ($?); restarting"; sleep 3; done

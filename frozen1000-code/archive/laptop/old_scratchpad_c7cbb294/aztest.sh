#!/bin/bash
# Probe the Azure APIM gateway: which auth header works, and which models/deployments it lists. Never prints the key.
set -a; . /home/rss/.codex-rss-azure/azure.env; set +a
B=https://openaiishit.azure-api.net/SHITOPENAI/openai/v1
for h in "api-key" "Ocp-Apim-Subscription-Key" "Authorization"; do
  if [ "$h" = Authorization ]; then H="Authorization: Bearer $AZURE_OPENAI_API_KEY"; else H="$h: $AZURE_OPENAI_API_KEY"; fi
  code=$(curl -s -o /tmp/az_models.json -w "%{http_code}" --max-time 30 -x http://127.0.0.1:18888 -H "$H" "$B/models")
  echo "header $h -> GET /models HTTP $code"
  [ "$code" = 200 ] && python3 -c "import json;d=json.load(open('/tmp/az_models.json'));print('models:', [m.get('id') for m in d.get('data',[])][:30])" && break
  head -c 300 /tmp/az_models.json | tr -d '\n' | sed 's/[A-Za-z0-9]\{30,\}/<redacted>/g'; echo
done
rm -f /tmp/az_models.json

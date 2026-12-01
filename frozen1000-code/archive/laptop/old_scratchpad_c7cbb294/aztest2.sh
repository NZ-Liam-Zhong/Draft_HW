#!/bin/bash
# Which auth header the APIM gateway takes, then one tiny Responses call. Never prints the key.
set -a; . /home/rss/.codex-rss-azure/azure.env; set +a
B=https://openaiisshit.azure-api.net/SHITOPENAI/openai/v1
BODY='{"model":"gpt-6-astra-5","input":"Reply with the single word READY","max_output_tokens":20}'
for h in "api-key" "Authorization" "Ocp-Apim-Subscription-Key"; do
  if [ "$h" = Authorization ]; then H="Authorization: Bearer $AZURE_OPENAI_API_KEY"; else H="$h: $AZURE_OPENAI_API_KEY"; fi
  code=$(curl -s -o /tmp/az_out.json -w "%{http_code}" --max-time 90 -x http://127.0.0.1:18888 -H "$H" -H "Content-Type: application/json" -d "$BODY" "$B/responses")
  echo "header $h -> POST /responses HTTP $code"
  python3 -c "
import json; d=json.load(open('/tmp/az_out.json'))
if 'output' in d:
    t=[c.get('text') for o in d['output'] for c in (o.get('content') or []) if c.get('text')]; print('  reply:', t[:1], '| model:', d.get('model'), '| usage:', d.get('usage',{}).get('total_tokens'))
else: print('  ', json.dumps(d)[:300])" 2>/dev/null || head -c 300 /tmp/az_out.json | sed 's/[A-Za-z0-9]\{30,\}/<redacted>/g'
  [ "$code" = 200 ] && break
done
rm -f /tmp/az_out.json

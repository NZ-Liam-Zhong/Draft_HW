cd /tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/triage
until [ $(gcloud storage ls 'gs://rss-frozen1000-sync/jobpool/claimed/*v3t*' 2>/dev/null | grep -c '\.md$') -eq 0 ] && [ $(gcloud storage ls 'gs://rss-frozen1000-sync/jobpool/queue/*v3t*' 2>/dev/null | grep -c '\.md$') -eq 0 ]; do sleep 120; done; echo ALLDONE2

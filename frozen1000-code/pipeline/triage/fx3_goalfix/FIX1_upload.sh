#!/bin/bash
# Upload changed v3 task files (run after `gcloud auth login` / gsutil reauth). 3 parallel, process_count 1.
cd /tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/v3
cat ../FIX1_changed_sids.txt | xargs -P 3 -I{} gsutil -o "GSUtil:parallel_process_count=1" -q cp {}/task.json gs://rss-frozen1000-sync/scratch/rewrite_v3/v3/{}/task.json
echo UPLOAD_DONE

#!/bin/bash
id=$1; shift
cat > /tmp/v3s_jobs/4_v3s_$id.md <<EOT
# Job $id (owner: v3s, laptop)
Runner: bash
Result: self
Needs: gpu
Timeout: 240
Purpose: grader v3 LIVE (level1 41aaeebb, doab_eval 679a827c, goal_settle eb25b6e1, negative_control 899a827a) re-run round 2 of $# frozen-1000 scenes: negative control, goal-settle, L1 x1 on the settled goal. Fixed staging (full twin incl. assets, NAS release copies for restaged scenes, md5 vs release table). Dry/offline sim only.
Est.: 1 job, $# scenes x 3 Isaac runs, ~30-60 min.
## Setup
mkdir -p ~/rss/pool/v3s_$id && cd ~/rss/pool/v3s_$id && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/v3s/v3s.tgz . && echo "0d0529824fa8956dad5dbbb15667da79  v3s.tgz" | md5sum -c - && tar xzf v3s.tgz
## Run
bash ~/rss/pool/v3s_$id/run_triage.sh $id $*
## Output
gs://rss-frozen1000-sync/jobpool/out/v3s/$id/ RESULT.md (first line '# $id DONE|FAILED'), summary.jsonl, out.tgz. Paths: only ~/rss/pool/v3s_$id/.
EOT

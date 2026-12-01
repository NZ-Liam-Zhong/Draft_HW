#!/bin/bash
id=$1; shift
cat > jobs/4_v3r_$id.md <<EOT
# Job $id (owner: v3r, laptop)
Runner: bash
Result: self
Needs: gpu
Timeout: 240
Purpose: grader v3 LIVE (level1 41aaeebb, doab_eval 679a827c, goal_settle eb25b6e1, negative_control 899a827a) re-run of $# frozen-1000 scenes with fixed v3 tasks: negative control, goal-settle, L1 x1 on the settled goal. Bundles from to_gcp/doability (md5 vs release table). Dry/offline sim only.
Est.: 1 job, $# scenes x 3 Isaac runs, ~30-60 min.
## Setup
mkdir -p ~/rss/pool/v3r_$id && cd ~/rss/pool/v3r_$id && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/v3r/v3r.tgz . && echo "5c11652b8fbd1578bcb7ecfe43c31d0b  v3r.tgz" | md5sum -c - && tar xzf v3r.tgz
## Run
bash ~/rss/pool/v3r_$id/run_triage.sh $id $*
## Output
gs://rss-frozen1000-sync/jobpool/out/v3r/$id/ RESULT.md (first line '# $id DONE|FAILED'), summary.jsonl, out.tgz. Paths: only ~/rss/pool/v3r_$id/.
EOT

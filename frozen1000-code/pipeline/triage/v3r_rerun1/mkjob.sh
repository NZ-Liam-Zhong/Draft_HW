#!/bin/bash
id=$1; shift
cat > jobs/4_v3r_$id.md <<EOT
# Job $id (owner: v3r, laptop)
Runner: bash
Result: self
Needs: gpu
Timeout: 240
Purpose: v3 RE-RUN round 1 of $# frozen-1000 scenes with fixed v3 tasks: negative control, goal-settle, L1 x1 on the settled goal, using the hosts' LIVE grader toolkit (md5s recorded in md5s.txt/RESULT). Dry/offline sim only.
Est.: 1 job, $# scenes x 3 Isaac runs, ~30-60 min.
## Setup
mkdir -p ~/rss/pool/v3r_$id && cd ~/rss/pool/v3r_$id && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/v3r/rr1/rr1.tgz . && echo "beb56db4648965eb8e558b5551b0e0ad  rr1.tgz" | md5sum -c - && tar xzf rr1.tgz
## Run
bash ~/rss/pool/v3r_$id/run_rerun.sh $id $*
## Output
gs://rss-frozen1000-sync/jobpool/out/v3r/$id/ RESULT.md (first line '# $id DONE|FAILED'), summary.jsonl, out.tgz. Paths: only ~/rss/pool/v3r_$id/.
EOT

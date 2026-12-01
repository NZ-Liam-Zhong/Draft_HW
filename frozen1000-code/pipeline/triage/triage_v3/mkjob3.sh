#!/bin/bash
# mkjob.sh <jobid> <sid>... -> jobs/4_v3t_<jobid>.md
id=$1; shift
cat > jobs/4_v3t_$id.md <<EOT
# Job $id (owner: v3t, laptop)
Runner: bash
Result: self
Needs: gpu
Timeout: 240
Purpose: grader v3 CANDIDATE triage of $# frozen-1000 scenes with v3 tasks: negative control, goal-settle, L1 x1 on the settled goal (dev toolkit carried in the job; bundles fetched from to_gcp/doability, md5 vs release table). Dry/offline sim only.
Est.: 1 job, $# scenes x 3 Isaac runs, ~30-60 min.
## Setup
mkdir -p ~/rss/pool/v3t_$id && cd ~/rss/pool/v3t_$id && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/v3t/tk3/tk3.tgz . && echo "a109be0d1d8823fd078237b68dbc9cdb  tk3.tgz" | md5sum -c - && tar xzf tk3.tgz
## Run
bash ~/rss/pool/v3t_$id/run_triage.sh $id $*
## Output
gs://rss-frozen1000-sync/jobpool/out/v3t/$id/ RESULT.md (first line '# $id DONE|FAILED'), summary.jsonl, out.tgz. Paths: only ~/rss/pool/v3t_$id/.
EOT

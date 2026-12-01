#!/bin/bash
# mkjob.sh <jid> <sid>... -> prints job md
J=$1; shift
cat <<MD
# Job $J (owner: v3e, laptop)
Runner: bash
Result: self
Needs: gpu
Timeout: 240
Purpose: grader v3 LIVE re-grade of eval-package scenes (no isaac/+twin bundle; flat scene.usda + doab/ files) with v3 tasks: negative control, goal-settle, L1 x1 on the settled goal. Live toolkit of the host (md5s recorded in RESULT.md). Dry/offline sim only.
Est.: 1 job, $# scenes x 3 Isaac runs, ~30-60 min.
## Setup
mkdir -p ~/rss/pool/v3e_$J && cd ~/rss/pool/v3e_$J && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/v3e/tk/v3e_tk.tgz . && echo "a5344b6579c37dd5c244943f4ab44cd5  v3e_tk.tgz" | md5sum -c - && tar xzf v3e_tk.tgz
## Run
bash ~/rss/pool/v3e_$J/run_eval.sh $J $*
## Output
gs://rss-frozen1000-sync/jobpool/out/v3e/$J/ RESULT.md (first line '# $J DONE|FAILED'), summary.jsonl, out.tgz. Paths: only ~/rss/pool/v3e_$J/.
MD

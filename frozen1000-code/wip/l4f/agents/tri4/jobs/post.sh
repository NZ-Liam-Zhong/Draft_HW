#!/bin/bash
# post.sh <job> <script> <timeout_min> <purpose...>: tar build/<job>, upload to jobpool/inputs/tri4/<job>/, post queue/4_tri4_<job>.md
JOB=$1; SCR=$2; TO=$3; shift 3; PUR="$*"; B=gs://rss-frozen1000-sync/jobpool; cd "$(dirname "$0")/build"
tar czf ../$JOB.tgz $JOB; M=$(md5sum ../$JOB.tgz | cut -c1-32); gsutil -q cp ../$JOB.tgz $B/inputs/tri4/$JOB/$JOB.tgz
cat > ../$JOB.md <<EOT
# Job $JOB (owner: tri4)
Runner: bash
Result: self
Timeout: $TO
Purpose: $PUR
Est.: 1 job, up to 3 Isaac slots, <= $TO min.
## Setup
mkdir -p ~/rss/pool/tri4_$JOB && cd ~/rss/pool/tri4_$JOB && gsutil -q cp $B/inputs/tri4/$JOB/$JOB.tgz . && echo "$M  $JOB.tgz" | md5sum -c - && tar xzf $JOB.tgz
## Run
bash ~/rss/pool/tri4_$JOB/$JOB/$SCR $JOB
## Output
$B/out/tri4/$JOB/ RESULT.md (first line '# $JOB DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_$JOB/.
EOT
gsutil -q cp ../$JOB.md $B/queue/4_tri4_$JOB.md && echo "posted $JOB $M"

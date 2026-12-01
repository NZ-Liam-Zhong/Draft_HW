#!/bin/bash
# usage: mkq.sh <id> <sid> <l1|pack> <twin_url> <goal_url> <cfg_url|-> [nl1] [desc] ["ENV=V ENV2=V"]
set -e; ID=$1 SID=$2 MODE=$3 TW=$4 GO=$5 CF=$6 NL=${7:-2} DESC=${8:-pkg6 realistic film} ENVA="${9:-}"
S=${FG1S:-531d0de48cccf692d9966c8b3860fa1a}; PK=${FG1PK:-ba7a9595e2146e2cf39b57dfdb156787}; B=gs://rss-frozen1000-sync
F=~/rss/agents/fg1/tk/q/4_fg1_$ID.md
cat > $F <<Q
# Job $ID (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- $MODE on pkg6 realistic film: $SID ($DESC)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat $B/jobpool/out/fg1/$ID/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + $MODE + $NL level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack ${FG1PKD:-31400aa0} in fg1pkg $PK (md5-checked). Writes only ~/rss/pool/fg1_$ID/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_$ID && gsutil -q cp $B/jobpool/inputs/fg1/fg1job_$S.sh ~/rss/pool/fg1_$ID/fg1job.sh && cd ~/rss/pool/fg1_$ID && echo '$S  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_$ID/fg1job.sh $ID $SID $PK $MODE $TW $GO $CF $NL $ENVA
## Output
Uploaded by the script to $B/jobpool/out/fg1/$ID/: RESULT.md (first line '# $ID DONE|FAILED'), out.tgz, bundle.tgz.
Q
gsutil -q cp $F $B/jobpool/queue/ && echo "queued $ID"

#!/bin/bash
# film_queue.sh [-p 5] [-t tk_md5] <crease|volbind|selfcoll|live> SID ... ('-' = sids on stdin): one pool job file per scene.
# Skips sids that already have the done marker or a live claim. Job id: <mode>_<sid tail 24>_<tk6>.
P=5; G=gs://rss-frozen1000-sync; B=$G/film_reexport; I=$G/jobpool/inputs/film/toolkit; TK=$(gsutil cat $I/LATEST | awk '{print $2}'); FJ=$(md5sum ~/rss/film_reexport/pooljob/filmjob.sh | cut -d' ' -f1)
while [ "${1:0:1}" = - ] && [ "$1" != - ]; do case $1 in -p) P=$2;; -t) TK=$2;; esac; shift 2; done
M=$1; shift; case $M in crease) DONE=CREASE; CL=claims_crease;; volbind) DONE=VOLBIND; CL=claims_volbind;; selfcoll) DONE=SELFCOLL; CL=claims_selfcoll;; live) DONE=LIVE; CL=claims_live;; livefull) DONE=LIVEFULL_NONE; CL=claims_livefull;; spot) DONE=SPOT; CL=claims_spot;; *) echo bad mode; exit 2;; esac
[ "${1:-}" = - ] && set -- $(awk '{print $1}')
for S in "$@"; do
  gsutil -q stat $B/out/$S/$DONE && { echo "skip done $S"; continue; }
  gsutil -q stat $B/$CL/$S && { echo "skip claimed $S"; continue; }
  gsutil -q stat $B/src/$S/UPLOADED || { echo "skip no-src $S"; continue; }
  J=${M}_$(echo $S | tail -c 25 | tr -c 'A-Za-z0-9_\n-' _)_${TK:0:6}; Q=$G/jobpool/queue/${P}_film_$J.md
  gsutil -q stat $Q && { echo "skip queued $J"; continue; }
  gsutil -q stat $G/jobpool/claimed/${P}_film_$J.md && { echo "skip pool-claimed $J"; continue; }
  cat <<J2 | gsutil -q cp - $Q
# Job $J (owner: film agent @ rss-fix-l4j). Template: jobpool/templates/film_reexport.md
Runner: bash
Result: self
Purpose: $M re-export of ONE scene $S through the film pipe (fr_scene ladder + all gates), publishes to film_reexport/out/<sid>/.
Est.: 1 Isaac slot (>= 6 GB GPU free), 30-90 min, ~2 cores, ~3 GB disk. Re-runnable from scratch after preemption.
Paths: writes only under ~/rss/pool/$J/; reads the live runtime (~/rss/isaac, ~/rss/robosimstudio, ~/rss/rss_real2sim_pipeline, ~/rss/isaac_doab) read-only.
Expects: shared usd_export = toolkit MANIFEST_$TK.txt shared_usd_export (else RESULT FAILED without running).
## Setup
mkdir -p ~/rss/pool/$J
gsutil cp $I/filmjob_$FJ.sh ~/rss/pool/$J/filmjob.sh
cd ~/rss/pool/$J && echo "$FJ  filmjob.sh" | md5sum -c -
## Run
bash ~/rss/pool/$J/filmjob.sh $J $S $M $TK
## Output
Written by the script itself: jobpool/out/film/$J/RESULT.md (first line '# $J DONE|FAILED|SKIPPED'), job.log, logs.tgz, line.json.
Bundles + $DONE marker go to film_reexport/out/$S/. SKIPPED (claimed elsewhere / held / already done / no src) is a success. Exit code is always 0.
J2
  echo "queued $J"; done

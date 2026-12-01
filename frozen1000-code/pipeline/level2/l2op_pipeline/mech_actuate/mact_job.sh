#!/bin/bash
# Layer-1 mechanism actuation test (mech_actuate) of one scene with a PINNED L2 toolkit. Re-runnable from scratch.
# usage: mact_job.sh <jobid> <sid> <toolkit_md5> [only=n1,n2] [release: <32-hex NAS scene.usda md5> | <index tsv gs/path> | U (unverified) | '' (default index)] [repeats, default 3] [mech_wall_s, default 1200]
# out:   gs://rss-frozen1000-sync/jobpool/out/l2op/<jobid>/ {RESULT.md, source.json, mech_actuate.json (per state + repeat), verdicts.txt, level2*.log (level2.log, level2_goal.log, level2_<state>_r<k>.log), job.log}
set -u
JOB=$1; SID=$2; TKM=$3; ONLY=${4:-}; REL=${5:-}; REPS=${6:-3}; MW=${7:-1200}
case $REL in '') RA=();; U) RA=(--allow-unverified);; *) if [[ $REL =~ ^[0-9a-f]{32}$ ]]; then RA=(--release-md5 $REL); else RA=(--release-index $REL); fi;; esac
B=gs://rss-frozen1000-sync; T=$B/jobpool/inputs/l2op/toolkit; M=$B/jobpool/inputs/l2op/mact; O=$B/jobpool/out/l2op/$JOB
RH=$HOME; W=$RH/rss/pool/$JOB/work; TKD=$W/tk   # pool rule: only ~/rss/pool/<jobid>/
T0=$(date +%s); rm -rf "$W"; mkdir -p "$W"; LOG=$W/job.log; exec > >(tee -a "$LOG") 2>&1
fail() { echo "FAILED: $*"; printf "# %s FAILED\nhost %s  %s\nreason: %s\n" "$JOB" "$(hostname)" "$(date -u +%FT%TZ)" "$*" > $W/RESULT.md
         gsutil -q cp $W/RESULT.md $LOG $O/; exit 2; }
echo "start $(date -u +%FT%TZ) host $(hostname) load $(cut -d' ' -f1 /proc/loadavg) job $JOB sid $SID tk $TKM"
# 0. runtime the toolkit does not carry (VM image): Isaac, robosimstudio venv, exporter, gcloud
for p in rss/isaac/bin/python rss/isaac/bin/python.real rss/robosimstudio/.venv/bin/python rss/rss_real2sim_pipeline/rss_isaac_export; do
  [ -e $RH/$p ] || fail "runtime missing on this VM: ~/$p"; done
# 1. toolkit (cached per md5)
if [ ! -f $TKD/OK ]; then
  mkdir -p $TKD; ok=0
  for i in 1 2 3; do gsutil -q cp $T/l2tk_$TKM.tgz $TKD/ && { ok=1; break; }; echo "toolkit fetch try $i failed rc=$?"; rm -f $TKD/l2tk_$TKM.tgz; sleep $((20*i)); done
  if [ $ok = 0 ]; then gsutil -q ls $T/l2tk_$TKM.tgz >/dev/null 2>&1 && fail "toolkit l2tk_$TKM.tgz download failed 3x (object exists; runner gsutil problem)" || fail "toolkit l2tk_$TKM.tgz not in $T"; fi
  [ "$(md5sum < $TKD/l2tk_$TKM.tgz | cut -c1-32)" = "$TKM" ] || fail "toolkit md5 mismatch"
  tar xzf $TKD/l2tk_$TKM.tgz -C $TKD && rm $TKD/l2tk_$TKM.tgz && touch $TKD/OK
fi
# 2. private HOME: everything symlinked to the real one except the pinned toolkit files (hard-linked copies)
H=$W/home; mkdir -p $H/rss/isaac_doab
for e in $RH/.[!.]* ; do case $(basename $e) in .claude*|.codex*|.gemini|.ssh|.bash_history) ;; *) ln -s $e $H/ ;; esac; done
for e in $RH/rss/*; do b=$(basename $e); case $b in isaac_doab|pool|gap_src) ;; *) [ -e $TKD/rss/$b ] || ln -s $e $H/rss/$b ;; esac; done
for e in $RH/rss/isaac_doab/*; do b=$(basename $e); case $b in level2|level2gap) ;; *) [ -e $TKD/rss/isaac_doab/$b ] || ln -s $e $H/rss/isaac_doab/$b ;; esac; done
cp -al $TKD/rss/. $H/rss/
( cd $TKD && md5sum -c --quiet MANIFEST.txt ) || fail "toolkit files changed after extract"
# 3. mact code (driver + routine) beside the toolkit
mkdir -p $W/mact; for f in mech_actuate.py mech_actuate_routine.py mact_source.py mact_vote.py; do ok=0; for i in 1 2 3; do gsutil -q cp $M/$f $W/mact/ && { ok=1; break; }; sleep $((15*i)); done; [ $ok = 1 ] || fail "fetch $f (3 tries)"; done
md5sum $W/mact/*.py
# 4. run
HOME=$H nice -n 5 $RH/rss/robosimstudio/.venv/bin/python $W/mact/mech_actuate.py $SID --work $W/run --only "$ONLY" --repeats "$REPS" --mech-wall "$MW" "${RA[@]}" > $W/mact.log 2>&1
rc=$?
up() { for t in 1 2 3; do gsutil -q cp "$@" </dev/null && return 0; echo "upload try $t failed ($*)"; sleep $((10*t)); done; return 1; }
[ -s $W/run/out/source.json ] && up $W/run/out/source.json $O/
grep -q '^REFUSED' $W/mact.log && fail "$(grep -m1 '^REFUSED' $W/mact.log)"
[ -s $W/run/out/verdicts.txt ] || fail "no verdicts (rc $rc): $(tail -3 $W/mact.log | tr '\n' ' ')"
SRCL=$(python3 -c "import json;s=json.load(open('$W/run/out/source.json'));print(s['kind'],s['bundle_url'],'usda',s['scene_usda_md5'],'verified',s['verified'],'release_md5',s.get('release_md5'))")
{ echo "# $JOB DONE"; echo "host $(hostname)  $(date -u +%FT%TZ)  wall $(( $(date +%s) - T0 )) s  driver rc $rc  toolkit l2tk_$TKM  repeats $REPS  mech_wall $MW s";
  echo "source $SRCL";
  echo; cut -f2- $W/run/out/verdicts.txt; } > $W/RESULT.md
up $W/run/out/mech_actuate.json $W/run/out/verdicts.txt $O/; up $W/run/out/level2*.log $W/mact.log $LOG $O/; up $W/RESULT.md $O/

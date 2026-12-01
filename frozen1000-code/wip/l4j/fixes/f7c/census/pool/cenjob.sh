#!/bin/bash
# f7c fed-pin census (bash runner). Usage: bash cenjob.sh <jobid> <part>   (part = part_NN, a list of sids in cenpkg.tgz)
# Per sid: fetch twin (film_src if UPLOADED else to_gcp), build it with the LIVE robosimstudio (no edits), list fed pins (census.py).
# Writes ONLY under ~/rss/pool/<jobid>/. Reads live ~/rss/robosimstudio (never modifies).
JOB=$1; PART=$2; B=gs://rss-frozen1000-sync; O=$B/jobpool/out/f7c/$JOB
J=$HOME/rss/pool/$JOB; mkdir -p $J; find $J -mindepth 1 -maxdepth 1 ! -name cenjob.sh -exec rm -rf {} +; cd $J || exit 0; T0=$(date +%s); exec > $J/job.log 2>&1
fin() { { echo "# $JOB $1"; echo "host $(hostname) part $PART runtime $(( ($(date +%s)-T0)/60 )) min"; echo "$2"; cat summary.txt 2>/dev/null; } > RESULT.md
  tar czf out.tgz job.log summary.txt res 2>/dev/null; gsutil -q cp out.tgz $O/out.tgz; gsutil -q cp RESULT.md $O/RESULT.md; exit 0; }
gsutil -q cp $B/jobpool/inputs/f7c/cenpkg.tgz pkg.tgz && tar xzf pkg.tgz && rm pkg.tgz || fin FAILED "pkg fetch/untar failed"
R=$HOME/rss/robosimstudio; [ -x $R/.venv/bin/python ] || fin FAILED "missing $R"
md5sum $R/robosimstudio/engines/superdex/bridge.py > toolkit_md5.txt
export OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
mkdir -p res tw
for SID in $(cat $PART); do
  rm -rf tw/$SID; mkdir -p tw/$SID
  if gsutil -q stat $B/film_reexport/src/$SID/UPLOADED; then gsutil -q -m cp -r $B/film_reexport/src/$SID/twin tw/$SID/; TS=film_src; else gsutil -q -m cp -r $B/to_gcp/doability/$SID/twin tw/$SID/; TS=to_gcp; fi
  [ -f tw/$SID/twin/scene.py ] || { echo "$SID FETCHFAIL" >> summary.txt; continue; }
  (cd $R && timeout 900 .venv/bin/python $J/census.py $J/tw/$SID/twin $J/res/$SID.json > $J/res/$SID.log 2>&1); rc=$?
  n=$(python3 -c "import json;print(len(json.load(open('res/$SID.json'))['fed']))" 2>/dev/null || echo ERR)
  echo "$SID $TS rc=$rc fed=$n" >> summary.txt; rm -rf tw/$SID
done
fin DONE "census done"

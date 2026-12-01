#!/bin/bash
# f7e pool job (bash runner). Usage: bash f7ejob.sh <jobid> <fric|fric4|fric5|fric6|fric7|fric8|band3|dual> <sid> <tgz_md5>
# Writes ONLY under ~/rss/pool/<jobid>/. Foreground; always exit 0; outcome in RESULT.md (first line '# <jobid> DONE|FAILED').
# Re-runnable from scratch (wipes the job dir). Reads live toolkit (~/rss/isaac, rss_real2sim_pipeline, robosimstudio), never modifies it.
JOB=$1; KIND=$2; SID=$3; MD5=$4; B=gs://rss-frozen1000-sync; O=$B/jobpool/out/f7e/$JOB
J=$HOME/rss/pool/$JOB; mkdir -p $J; find $J -mindepth 1 -maxdepth 1 ! -name f7ejob.sh -exec rm -rf {} +; cd $J || exit 0; T0=$(date +%s); exec > $J/job.log 2>&1
fin() { st=$1; shift; { echo "# $JOB $st"; echo "host $(hostname) kind $KIND sid $SID tgz $MD5 runtime $(( ($(date +%s)-T0)/60 )) min"; echo "$@";
  [ -f run.out ] && grep -E " rc=|STOP|DONE" run.out; } > RESULT.md
  gsutil -q cp job.log $O/job.log; [ -f run.out ] && gsutil -q cp run.out $O/run.out; gsutil -q cp RESULT.md $O/RESULT.md; exit 0; }
case $KIND in fric|fric4|fric5) fin FAILED "SUPERSEDED by fric6 (stale toolkit); not run";; fric6) TGZ=fric_v6/f7e_fric_v6.tgz; S=run_c15.sh; M=C15DONE;; fric7) TGZ=fric_v7/f7e_fric_v7.tgz; S=run_c15.sh; M=C15DONE;; fric8) TGZ=fric_v8/f7e_fric_v8.tgz; S=run_c15.sh; M=C15DONE;; fric9) TGZ=fric_v9/f7e_fric_v9.tgz; S=run_c15.sh; M=C15DONE;; band3) TGZ=band_l1_v3/f7e_band_l1_v3.tgz; S=run_band.sh; M=BANDDONE;;
  dual) TGZ=dual_v1/f7e_dual_v1.tgz; S=run_dual.sh; M=DUALDONE;;
  *) fin FAILED "unknown kind $KIND";; esac
gsutil -q cp $B/jobpool/inputs/f7e/$TGZ pkg.tgz || fin FAILED "fetch $TGZ failed"
[ "$(md5sum pkg.tgz | cut -d' ' -f1)" = "$MD5" ] || fin FAILED "pkg md5 $(md5sum pkg.tgz | cut -d' ' -f1) != $MD5"
tar xzf pkg.tgz && rm pkg.tgz && echo $SID > one.txt || fin FAILED "untar failed"
for p in $HOME/rss/isaac/bin/python $HOME/rss/robosimstudio/.venv $HOME/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py; do
  [ -e $p ] || fin FAILED "missing runtime $p"; done
export OMNI_KIT_ACCEPT_EULA=YES
if [ $KIND = fric ] || [ $KIND = fric4 ] || [ $KIND = fric5 ] || [ $KIND = fric6 ] || [ $KIND = fric7 ] || [ $KIND = fric8 ] || [ $KIND = fric9 ]; then bash ./run_c15.sh one.txt > run.out 2>&1
  tar czf fric_out.tgz run.out table_one*.txt work/*/*.out work/*/*/after/level1/level1_result.json work/*/*/after/start/*.json \
    work/*/*/staged/isaac/manifest.json work/*/*/after/*.log work/*/*/after/reexport.json 2>/dev/null
  gsutil -q cp fric_out.tgz $O/fric_out.tgz
elif [ $KIND = dual ]; then bash ./run_dual.sh $SID > run.out 2>&1
  tar czf dual_out.tgz run.out dual.log pull.log diff_new_head.txt dual2/*/*/manifest.json 2>/dev/null
  gsutil -q cp dual_out.tgz $O/dual_out.tgz
else VARS=new JOBID=$JOB bash ./run_band.sh one.txt > run.out 2>&1; fi
tail -1 run.out | grep -q $M && fin DONE "marker $M" || fin FAILED "no $M in run.out: $(tail -2 run.out | tr '\n' ' ')"

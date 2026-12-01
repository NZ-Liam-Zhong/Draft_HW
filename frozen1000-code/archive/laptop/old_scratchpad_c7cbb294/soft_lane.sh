#!/bin/bash
# soft_lane.sh <list> <host> <root> <gpu> <lane>: claim scenes from <list>, export them on <host> with the soft fix,
# pull the results to soft_check/<scene>/ (laptop) and clean the host. Nothing is written to the NAS.
LIST=$1; H=$2; R=$3; GPU=$4; L=$5; S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
CL=$S/soft_claims; OUTD=$S/soft_check; LOG=$S/soft_check.log; NAS=/mnt/nas/Finished_Scenes/rss; mkdir -p $CL $OUTD
sh_() { ssh -n -o BatchMode=yes $H "$@" 2>&1 | grep -v setlocale; }
while read -r s <&3; do
  [ -n "$s" ] || continue; mkdir $CL/$s 2>/dev/null || continue
  sh_ "mkdir -p $R/$s" >/dev/null
  rsync -a --exclude run -e "ssh -o BatchMode=yes" $NAS/$s/twin/ $H:$R/$s/twin/ < /dev/null || { echo "$(date +%T) $L $s push failed" >> $LOG; continue; }
  out=$(sh_ "bash $R/soft_run.sh $s $GPU $R" | tr '\n' ' ')
  mkdir -p $OUTD/$s; rsync -a -e "ssh -o BatchMode=yes" $H:$R/$s/isaac $H:$R/$s/logs $OUTD/$s/ < /dev/null
  echo "$(date +%T) lane$L/$H/gpu$GPU $s: $out" >> $LOG
  sh_ "rm -rf $R/$s" >/dev/null
done 3< "$LIST"
echo "$(date +%T) lane$L done" >> $LOG

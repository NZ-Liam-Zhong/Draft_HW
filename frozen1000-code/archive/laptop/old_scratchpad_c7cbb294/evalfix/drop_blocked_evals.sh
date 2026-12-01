#!/bin/bash
# drop_blocked_evals.sh (user rule 2026-11-09): an eval rebuild from evalfail17.txt whose retry was content-blocked
# again is dropped and removed from the eval set (laptop eval_rebuild_ids.txt, D/C runner evalrebuild_ids.txt), and
# logged in eval_dropped.txt. Nothing is deleted: host results and sources stay as they are (job.json is gone, so the
# runner does not rebuild it). Prints one line per drop.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
for h in D C; do
  hh=rss-$(echo $h | tr DC dc)-u; ids=$(awk -v h=$h '$2==h{print $1}' $S/evalfail17.txt | tr '\n' ' ')
  blocked=$(ssh -n -o BatchMode=yes $hh "cd ~/rss; for s in $ids; do r=results/\${s}__codex/status.json; [ -f \$r ] && grep -q content_blocked \$r && echo \$s; done" 2>/dev/null | grep -v setlocale)
  for s in $blocked; do
    grep -qx "$s" $S/eval_rebuild_ids.txt || continue   # already dropped
    for hx in rss-d-u rss-c-u; do
      ssh -n -o BatchMode=yes $hx "f=~/rss/runner/evalrebuild_ids.txt; [ -f \$f ] && grep -qx $s \$f && { cp -p \$f \$f.bak_cfdrop; grep -vx $s \$f.bak_cfdrop > \$f; }" 2>/dev/null
    done
    cp -p $S/eval_rebuild_ids.txt $S/eval_rebuild_ids.txt.bak_cfdrop; grep -vx "$s" $S/eval_rebuild_ids.txt.bak_cfdrop > $S/eval_rebuild_ids.txt
    [ -f $S/runner/eval_rebuild_ids.txt ] && grep -qx "$s" $S/runner/eval_rebuild_ids.txt && { cp -p $S/runner/eval_rebuild_ids.txt $S/runner/eval_rebuild_ids.txt.bak_cfdrop; grep -vx "$s" $S/runner/eval_rebuild_ids.txt.bak_cfdrop > $S/runner/eval_rebuild_ids.txt; }
    printf "%s\tAzure content filter blocked the build twice (retry 2026-11-09); dropped and removed from the eval set (user)\t%s\n" "$s" "$(date -u +%Y%m%dT%H%M%SZ)" >> $S/eval_dropped.txt
    echo "dropped $s ($h)"
  done
done

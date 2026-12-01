#!/bin/bash
# Standing approval (user, 2026-11-06): deliver a hand fix automatically once its diag passes Isaac on the current
# handfix/twin/scene.py (deliver_handfix.sh enforces both). Extra guard: hold for review if the fix lost >10% of the
# rigid bodies or soft pieces. Note text: handfix/NOTE.md (written by whoever made the fix). Loops every 5 min.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; NASR=/mnt/nas/Finished_Scenes/rss
Q=/autodl-fs/data/rss/hosts/C/exportq; D=/autodl-fs/data/rss/hosts/C/diag; LOG=$S/autodeliver.log
while true; do
  for h in $(ls -d $NASR/*/handfix/twin 2>/dev/null); do
    s=$(basename $(dirname $(dirname $h))); n=$NASR/$s
    grep -qx "$s" $S/autodeliver_held.txt 2>/dev/null && continue
    st=$(ssh -o BatchMode=yes rss-c "ls $Q/diag_$s.req.json $Q/diag_$s.work.json 2>/dev/null | wc -l; python3 -c \"import json;c=json.load(open('$D/$s/isaac/isaac_check.json'));print('PASS' if c.get('ok') else 'FAIL', c.get('rigid_bodies_in_stage',0), len(c.get('deformables') or []))\" 2>/dev/null; cmp -s $D/$s/twin/scene.py /dev/stdin && echo SAME || echo DIFF" < $h/scene.py 2>/dev/null | grep -v setlocale | tr '\n' ' ')
    set -- $st; pend=$1; v=$2; nb=$3; nd=$4; same=$5
    [ "$pend" = 0 ] && [ "$v" = PASS ] && [ "$same" = SAME ] || continue
    read ob od < <(python3 -c "import json;c=json.load(open('$n/isaac/isaac_check.json'));print(c.get('rigid_bodies_in_stage',0), len(c.get('deformables') or []))" 2>/dev/null || echo "0 0")
    # removals / softening within the user-approved bounds (2026-11-06, fix_rules.py); anything else is held
    fr=$(python3 -I $S/fix_rules.py $n/twin/scene.py $h/scene.py $h/task.json $h/../NOTE.md $ob $nb $od $nd)
    if [ $? -ne 0 ]; then
      echo "$(date +%T) $s: HELD for review: $fr" >> $LOG; echo $s >> $S/autodeliver_held.txt; continue; fi
    python3 -c "import json,sys;c=json.loads(sys.argv[1])['changes'];c and open(sys.argv[2],'w').write(chr(10).join(c)+chr(10))" "$fr" $h/../FIX_CHANGES.txt
    note=$(cat $h/../NOTE.md 2>/dev/null || echo "Hand fix (see handfix.diff).")
    echo "$(date +%T) $s: delivering (bodies $ob->$nb, soft $od->$nd)" >> $LOG
    bash $S/deliver_handfix.sh "$s" "$note" >> $LOG 2>&1
  done
  sleep 300
done

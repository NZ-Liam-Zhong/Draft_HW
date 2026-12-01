#!/bin/bash
# Slot balancer (2026-11-12): every 2 min, find doability sessions that have waited > 180 s for an Isaac slot and move
# them (with their saved files) to the VM with the most free slots (needs >= 2 free). Prints one line per move.
P=domino-514406
VMS="rss-fix-l4:asia-southeast1-a:4 rss-fix-l4b:asia-southeast1-a:4 rss-fix-l4c:asia-southeast1-b:8 rss-fix-l4d:asia-southeast1-c:8"
probe='h=0; act=""; for p in $(pgrep -f "^/home/test/rss/isaac/bin/python.real"); do h=$((h+1)); act="$act $(readlink /proc/$p/cwd)"; done; w=0; for p in $(pgrep -f "^/bin/bash /home/test/rss/isaac/bin/python"); do w=$((w+1)); et=$(ps -o etimes= -p $p | tr -d " "); c=$(readlink /proc/$p/cwd); case " $act " in *" $c "*) continue;; esac; case "$c" in */twins/*__level*) [ "$et" -gt 180 ] && echo "WAIT ${c##*/twins/}";; esac; done; echo "SLOTS $h $w"'
while true; do
  declare -A free; waiting=()
  for v in $VMS; do
    IFS=: read n z cap <<< "$v"
    out=$(timeout 40 gcloud compute ssh $n --project $P --zone $z --command "$probe" 2>/dev/null)
    read h w <<< "$(echo "$out" | awk '/^SLOTS/{print $2, $3}')"
    [ -z "$h" ] && continue
    free[$n]=$((cap - h - w))
    for t in $(echo "$out" | awk '/^WAIT/{print $2}'); do waiting+=("$n:$z:$t"); done
  done
  for item in "${waiting[@]}"; do
    IFS=: read src sz twin <<< "$item"
    sid=${twin%__level*}; lvl=level${twin##*__level}
    best=""; bf=1
    for v in $VMS; do IFS=: read n z cap <<< "$v"; [ "$n" = "$src" ] && continue; f=${free[$n]:-0}; [ $f -gt $bf ] && { best=$n:$z; bf=$f; }; done
    [ -z "$best" ] && continue
    IFS=: read dn dz <<< "$best"
    timeout 200 gcloud compute ssh $src --project $P --zone $sz --command "bash ~/rss/migrate_out.sh $lvl $sid" >/dev/null 2>&1 || continue
    mins=60; [ "$lvl" = "level1" ] && mins=30; [ "$lvl" = "level2a" ] && mins=90
    timeout 200 gcloud compute ssh $dn --project $P --zone $dz --command "cd ~/rss && bash migrate_in.sh $lvl $mins $sid" >/dev/null 2>&1 \
      && { echo "$(date +%H:%M:%S) moved $sid ($lvl) $src -> $dn"; free[$dn]=$((bf - 1)); }
  done
  unset free
  sleep 240
done

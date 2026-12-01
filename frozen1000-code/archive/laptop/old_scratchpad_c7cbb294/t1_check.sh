cd ~/rss; while read s; do d=sources/$s; p=$d/previous_attempts.md
[ -d $d ] || { echo "$s|nosrc"; continue; }
if [ -e $p ]; then grep -q "brief corrected 2026-11-07" $p && b=new || b=OLD; else b=nobrief; fi
[ -e $p.bak_softall ] && bk=bak || bk=nobak
r=""; for x in results/${s}__*; do [ -e "$x" ] || continue; st=nostatus; [ -e $x/status.json ] && st=status; r="$r $(basename $x):$st:$(stat -c %y $x | cut -c1-19)"; done
echo "$s|$b|$bk|$r"; done

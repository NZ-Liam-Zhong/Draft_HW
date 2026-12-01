#!/bin/bash
# deliver_handfix.sh <scene> "<note>": deliver <scene>/handfix/twin with the Isaac export from its last diag run on C
# (/autodl-fs/data/rss/hosts/C/diag/<scene>/isaac). Refuses unless that export passes Isaac (current rules).
# Keeps twin.pre_handfix/ and isaac.pre_handfix/, writes HANDFIX.md (+ handfix.diff), removes defect notes. 2026-11-06.
s=$1; note=$2; NAS=/mnt/nas/Finished_Scenes/rss/$s; R=/autodl-fs/data/rss/hosts/C/diag/$s
LOG=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/pull_retrofits_gem.log
[ -d $NAS/handfix/twin ] || { echo "$s: no handfix/twin"; exit 1; }
T=$(mktemp -d /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/hfdel.XXXX)
rsync -az -e "ssh -o BatchMode=yes" rss-c:$R/isaac/ $T/isaac/ < /dev/null || { echo "$s: no diag export on C"; exit 1; }
v=$(python3 -c "import json;c=json.load(open('$T/isaac/isaac_check.json'));print('PASS '+str(c.get('tolerance')) if c.get('ok') else 'FAIL')")
[[ "$v" == PASS* ]] || { echo "$s: diag export does not pass ($v)"; rm -rf $T; exit 1; }
# the diag export must be of the current handfix scene.py
cmp -s <(ssh -n -o BatchMode=yes rss-c "cat /autodl-fs/data/rss/hosts/C/diag/$s/twin/scene.py" 2>/dev/null) $NAS/handfix/twin/scene.py || { echo "$s: diag export is not of the current handfix/twin/scene.py; re-run diag"; rm -rf $T; exit 1; }
diff -u $NAS/twin/scene.py $NAS/handfix/twin/scene.py > $NAS/handfix.diff
[ -e $NAS/twin.pre_handfix ] || mv $NAS/twin $NAS/twin.pre_handfix
[ -e $NAS/isaac.pre_handfix ] || mv $NAS/isaac $NAS/isaac.pre_handfix
rm -rf $NAS/twin $NAS/isaac; cp -a $NAS/handfix/twin $NAS/twin && cp -a $T/isaac $NAS/isaac
printf "# Hand fix (2026-11-06)\n\n%s\nIsaac: %s (current rules: soft pieces may not move more than 100 mm strict). The change is handfix.diff; the previous twin and export are twin.pre_handfix/ and isaac.pre_handfix/.\n" "$note" "$v" > $NAS/HANDFIX.md
rm -f $NAS/CLOTH_NOTE.md $NAS/SOFT_MOTION_NOTE.md; rm -rf $NAS/handfix $T
# 2026-11-07: a fixed scene's KNOWN_FAILING.md is now history, not a current defect (kept, renamed)
[ -f $NAS/KNOWN_FAILING.md ] && mv $NAS/KNOWN_FAILING.md $NAS/KNOWN_FAILING.resolved_$(date +%Y%m%d%H%M).md
echo "$(date +%T) handfix $s: DELIVERED ($v)" | tee -a $LOG

#!/bin/bash
# vm_sync.sh VM [--check]   bring VM's shared toolkit files (shared_deploy.py SHARED list) to the live md5s.
# live md5 of a file = majority md5 across reachable reference VMs (needs >=3 agreeing). Source = a ref VM holding it.
# Per file: backup <file>.bak_<oldmd5> (or .bak_absent marker), write temp, mv atomically, verify md5. --check = report only.
# Never on rss-fix-l4m (model-compare experiment installs its own code).
set -u
VM=${1:?usage: vm_sync.sh VM [--check]}; [[ $VM == rss-* ]] || VM=rss-fix-$VM; MODE=${2:-sync}
[ "$VM" = rss-fix-l4m ] && { echo "REFUSED: rss-fix-l4m is reserved for the model-compare experiment"; exit 2; }
T=$(dirname "$0"); FLEET=$T/fleet.tsv
SD=/home/test/rss_coordinator/tools/shared_deploy.py
LOG=~/rss_coordinator/vm_sync.log
REFS="rss-fix-l4 rss-fix-l4b rss-fix-l4d rss-fix-l4e rss-fix-l4f rss-fix-l4i rss-fix-l4j"
S="ssh -o BatchMode=yes -o ConnectTimeout=20"
host(){ z=$(awk -v v="$1" '$1==v{print $2}' $FLEET); [ -n "$z" ] || { echo "unknown VM $1" >&2; return 1; }; echo "$1.$z.domino-514406"; }
FILES=$(python3 -c "import importlib.util as u; s=u.spec_from_file_location('sd','$SD'); m=u.module_from_spec(s); s.loader.exec_module(m); print(' '.join(m.SHARED))")
# + deploy-ledger files (every file ever deployed via shared_deploy; cached 30 min) + vm_sync_extra.txt (rss_isaac_export etc.)
LC=~/rss_coordinator/.ledger_files
if [ ! -s $LC ] || [ $(( $(date +%s) - $(stat -c %Y $LC) )) -gt 1800 ]; then
  timeout 170 $S rss-fix-l4d.asia-southeast1-c.domino-514406 'gsutil cat "gs://rss-frozen1000-sync/deploy/ledger/*"' 2>/dev/null | python3 -c "
import json,sys
s=sys.stdin.read(); d=json.JSONDecoder(); i=0; fs=set()
while i<len(s):
    while i<len(s) and s[i].isspace(): i+=1
    if i>=len(s): break
    try: o,i=d.raw_decode(s,i)
    except Exception: break
    if o.get('file'): fs.add(o['file'])
print('\n'.join(sorted(fs)))" > $LC.tmp && [ -s $LC.tmp ] && mv $LC.tmp $LC
fi
FILES=$(printf '%s\n' $FILES $(cat $LC 2>/dev/null) $(grep -v '^#' $T/vm_sync_extra.txt) | sort -u | tr '\n' ' ')
Q="cd ~/rss && for f in $FILES; do [ -f \$f ] && echo \"\$f \$(md5sum < \$f | cut -c1-8)\" || echo \"\$f -\"; done"
TH=$(host $VM) || exit 1
tmp=$(mktemp -d); trap 'rm -rf $tmp' EXIT
for r in $REFS; do [ $r = $VM ] && continue; timeout 60 $S $(host $r) "$Q" > $tmp/$r 2>/dev/null || rm -f $tmp/$r; done
timeout 60 $S $TH "$Q" > $tmp/TARGET || { echo "$VM unreachable"; exit 1; }
nref=$(ls $tmp | grep -vc TARGET); [ $nref -ge 3 ] || { echo "only $nref reference VMs reachable; abort"; exit 1; }
rc=0; changed=0
for f in $FILES; do
  live=$(cat $(ls -d $tmp/* | grep -v TARGET) | awk -v f=$f '$1==f && $2!="-"{print $2}' | sort | uniq -c | sort -rn | awk 'NR==1 && $1>=3{print $2}')
  cur=$(awk -v f=$f '$1==f{print $2}' $tmp/TARGET)
  if [ -z "$live" ]; then echo "SKIP  $f (no live majority)"; continue; fi
  [ "$cur" = "$live" ] && continue
  if [ "$MODE" = --check ]; then echo "DRIFT $f $cur -> $live"; rc=3; continue; fi
  if [ "$MODE" = --verify ]; then [ "$cur" = - ] && echo "MISSING $f (allowed on fixed VMs)" || { echo "MISMATCH $f $cur != live $live"; rc=1; }; continue; fi
  src=$(grep -l "^$f $live\$" $tmp/rss-* | head -1 | xargs basename)
  bak=".bak_$cur"; [ "$cur" = - ] && bak=""
  timeout 120 $S $(host $src) "cat ~/rss/$f" | timeout 120 $S $TH "set -e; cd ~/rss; mkdir -p \$(dirname $f); t=\$(mktemp $f.sync.XXXX); cat > \$t; [ \$(md5sum < \$t | cut -c1-8) = $live ] || { rm -f \$t; echo BADCOPY; exit 9; }; [ -n '$bak' ] && cp -p $f $f$bak; chmod --reference=$f \$t 2>/dev/null || true; mv \$t $f"
  now=$(timeout 60 $S $TH "md5sum < ~/rss/$f | cut -c1-8")
  if [ "$now" = "$live" ]; then echo "SYNC  $f $cur -> $live (from ${src#rss-fix-})"; changed=$((changed+1))
     echo "$(date -u +%FT%TZ) $VM $f $cur -> $live from $src" >> $LOG
  else echo "FAIL  $f now=$now want=$live"; rc=1; fi
done
# Spot runners: keep ~/rss/pool_runner/pool_runner.sh == the laptop copy (tools/pool_runner.sh); the loop picks it up on its next start
if [[ $VM == rss-pool-* ]] && [ "$MODE" != --check ]; then
  lm=$(md5sum < $T/pool_runner.sh | cut -c1-8); rm_=$(timeout 30 $S $TH "md5sum < ~/rss/pool_runner/pool_runner.sh 2>/dev/null | cut -c1-8")
  if [ "$lm" != "$rm_" ]; then timeout 60 $S $TH "mkdir -p ~/rss/pool_runner; cat > ~/rss/pool_runner/pool_runner.sh.new && mv ~/rss/pool_runner/pool_runner.sh.new ~/rss/pool_runner/pool_runner.sh" < $T/pool_runner.sh && echo "SYNC  pool_runner.sh ${rm_:--} -> $lm"; fi
  # 2026-11-16: snapshot runners carried MAXJOBS=2 (32 cores, 23 GB L4 idle at ~10%); 6 lanes + 1 Isaac slot reserved for L1 re-scores
  # 2026-11-18 (evaluator contention data): 6 Isaac jobs per L4 = 7-20x slower each, less total throughput; MAXJOBS 6 -> 3
  timeout 30 $S $TH "c=~/rss/pool_runner/config; grep -qx MAXJOBS=3 \$c 2>/dev/null || { grep -v '^MAXJOBS=' \$c 2>/dev/null > \$c.new; echo MAXJOBS=3 >> \$c.new; mv \$c.new \$c; echo 'SYNC  config MAXJOBS=3'; }"
fi
# final verification of EVERY file with a live majority; mismatch -> HOLD_SYNC (pool_runner claims nothing) and no sync marker
if [ "$MODE" = --verify ]; then   # fixed VMs (pool_runner on l4/l4e/l4i/l4j/l4k): verify only, never copy
  if [ $rc = 0 ]; then timeout 60 $S $TH "rm -f ~/rss/pool_runner/HOLD_SYNC; date -u +%FT%TZ > ~/rss/.vm_sync_ok"
  else timeout 60 $S $TH "mkdir -p ~/rss/pool_runner; echo '$(date -u +%FT%TZ) vm_sync --verify: toolkit mismatch' > ~/rss/pool_runner/HOLD_SYNC"; echo "$(date -u +%FT%TZ) $VM HOLD_SYNC (verify)" >> $LOG; fi
  echo "$VM: verify done rc=$rc"; exit $rc
fi
if [ "$MODE" != --check ]; then
  timeout 60 $S $TH "$Q" > $tmp/AFTER || { echo "$VM verify read failed"; exit 1; }
  bad=0
  for f in $FILES; do
    live=$(cat $(ls -d $tmp/rss-*) | awk -v f=$f '$1==f && $2!="-"{print $2}' | sort | uniq -c | sort -rn | awk 'NR==1 && $1>=3{print $2}')
    [ -z "$live" ] && continue
    now=$(awk -v f=$f '$1==f{print $2}' $tmp/AFTER); [ "$now" = "$live" ] || { echo "MISMATCH $f $now != live $live"; bad=$((bad+1)); }
  done
  if [ $bad = 0 ] && [ $rc = 0 ]; then timeout 60 $S $TH "rm -f ~/rss/pool_runner/HOLD_SYNC; date -u +%FT%TZ > ~/rss/.vm_sync_ok"   # pool_runner waits for this after boot
  else timeout 60 $S $TH "mkdir -p ~/rss/pool_runner; echo '$(date -u +%FT%TZ) vm_sync: $bad mismatching file(s)' > ~/rss/pool_runner/HOLD_SYNC"; rc=1
       echo "$(date -u +%FT%TZ) $VM HOLD_SYNC: $bad mismatching" >> $LOG; fi
fi
echo "$VM: $([ $MODE = --check ] && echo check || echo sync) done, changed=$changed rc=$rc"; exit $rc

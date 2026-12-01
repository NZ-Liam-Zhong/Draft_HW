#!/bin/bash
# L2g fleet gap caps for dev runs: block until a new Level 2 Isaac op may start on this VM, then claim it.
# cap = 3 on 32-core / 2 on 16-core; 2 while level1.py / dq / dqq runs; no start while load1 > 1.2 x cores.
# Check + claim under flock; a claim (stamp file) counts as a running op for 120 s, until its Isaac process shows up.
D=~/rss/doab_level2gap/dev/.l2g_cap; mkdir -p $D
c=$(nproc); cap=$([ $c -ge 32 ] && echo 3 || echo 2)
while :; do
  exec 9>$D/lock; flock 9
  find $D -name "claim.*" -mmin +2 -delete 2>/dev/null
  if [ -e $D/HOLD ]; then flock -u 9; exec 9>&-; sleep 30; continue; fi
  ops=$(ps -eo args | grep "python.real" | grep -E "level2(/level2|gap/level2_parkfix)\.py|level2\.py --bundle" | grep -v grep | wc -l)
  # L2h: a gap JOB holds its slot between repeats/retries too (no level2.py alive then): count run_gap.py jobs
  rg=$(ps -eo args | grep -E "^[^ ]*/python[0-9.]* [^ ]*/run_gap\.py " | grep -v grep | wc -l)
  [ $rg -gt $ops ] && ops=$rg
  cl=$(ls $D | grep -c "^claim\.")
  l1=$(ps -eo args | grep "python.real" | grep -E "level1\.py|/dq\.py|/dqq\.py" | grep -v grep | wc -l)
  cc=$cap; [ $l1 -gt 0 ] && [ $cc -gt 2 ] && cc=2
  ld=$(cut -d' ' -f1 /proc/loadavg)
  if [ $((ops + cl)) -lt $cc ] && awk -v l=$ld -v c=$c 'BEGIN{exit !(l<1.2*c)}'; then touch $D/claim.$$; flock -u 9; exit 0; fi
  flock -u 9; exec 9>&-
  sleep 30
done

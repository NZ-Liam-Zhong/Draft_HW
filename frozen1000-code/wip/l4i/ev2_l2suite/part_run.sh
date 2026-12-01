#!/bin/bash
# evaluator2 L2 suite gate: run one part on a pool runner (bash or LLM). usage: bash pkg/part_run.sh <jobid> <part>
# cwd = the job dir (~/rss/pool/...); everything stays under ./pkg. At most 2 Isaac runs at once (xargs -P 2).
# Uploads out/evaluator2/<jobid>/{<jobid>_out.tgz,RESULT.md}; RESULT.md first line '# <jobid> DONE|FAILED' (Result: self).
id=$1; p=$2; B=gs://rss-frozen1000-sync/jobpool; O=$B/out/evaluator2/$id; t0=$(date +%s)
cd pkg || exit 1
rm -rf jobs pool_run.log
# preflight: the runner must have what run_gap reads outside the job dir; otherwise FAIL at once with the reason
# (2026-11-15: rss-fix-l4k has no ~/rss/gap_src -> every run there died in graph_check as 'graph', 3 parts wasted)
miss=""
for need in "$HOME/rss/gap_src/graph-as-policy/gap-core/src/gap_core" "$HOME/rss/isaac/bin/python" \
         "$HOME/rss/robosimstudio/.venv/bin/python" "$HOME/rss/group_ops.py"; do [ -e "$need" ] || miss="$miss $need"; done
if [ -n "$miss" ]; then
  { echo "# $id FAILED"; echo "- host: $(hostname)  runner is missing:$miss (nothing run; requeue on a runner that has them)"; } > RESULT.md
  gsutil -q cp RESULT.md $O/RESULT.md; exit 1
fi
n=$(wc -l < part$p.txt)
xargs -P 2 -L 1 bash ./run_one.sh < part$p.txt > pool_run.log 2>&1
rc=$?
done_n=$(grep -l '^JOBDONE' jobs/*/*/run.out 2>/dev/null | wc -l)
tar czf ${id}_out.tgz --exclude='*.mp4' --exclude='*.usd*' --exclude='live' jobs pool_run.log MD5S.txt
gsutil -q cp ${id}_out.tgz $O/${id}_out.tgz
st=FAILED; [ "$done_n" = "$n" ] && st=DONE
{ echo "# $id $st"; echo "- host: $(hostname)  xargs rc: $rc  runs JOBDONE: $done_n/$n  wall_min: $(( ($(date +%s)-t0)/60 ))";
  echo "- MD5S:"; sed 's/^/  /' MD5S.txt; } > RESULT.md
gsutil -q cp RESULT.md $O/RESULT.md
[ $st = DONE ]

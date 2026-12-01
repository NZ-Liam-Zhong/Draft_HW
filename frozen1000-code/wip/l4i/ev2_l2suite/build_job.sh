#!/bin/bash
# evaluator2 Level 2 regression suite: build + post a pool gate.  Run on a VM (gcloud):
#   build_job.sh JOB NPARTS PRIO [relpath=candidate_file ...]
# e.g. build_job.sh l2s_1c1af7d5 4 5 level2/level2.py=/tmp/x/level2.py
# arms/base = this VM's live ~/rss/isaac_doab (top-level .py, level2/, level2gap/); arms/cand = base + overlays
# (no overlay = A/A only). POST=0: build only (no upload, no queue file).. Each part runs its groups on base, base again (label base2, A/A noise) and cand.
set -euo pipefail
JOB=$1; NP=$2; PRIO=$3; shift 3
S=$(cd "$(dirname "$0")"; pwd); W=/tmp/ev2_l2suite/$JOB; P=$W/pkg; B=gs://rss-frozen1000-sync/jobpool
rm -rf "$W"; mkdir -p "$P/arms/base" "$P/graphs"
cd ~/rss/isaac_doab
rsync -a --exclude '__pycache__' --exclude '*.bak*' --exclude '*.orig' --include '*.py' --include 'level2/***' \
  --include 'level2gap/***' --exclude '*' ./ "$P/arms/base/"
# overlays: "rel=file" -> cand only; "base:rel=file" -> base AND cand (a candidate stacked on a not-yet-live base)
for ov in "$@"; do case $ov in base:*) ov=${ov#base:}; rel=${ov%%=*}; src=${ov#*=}; [ -f "$P/arms/base/$rel" ] || { echo "no $rel in arm"; exit 1; }; cp "$src" "$P/arms/base/$rel";; esac; done
cp -a "$P/arms/base" "$P/arms/cand"
for ov in "$@"; do case $ov in base:*) ;; *) rel=${ov%%=*}; src=${ov#*=}; [ -f "$P/arms/cand/$rel" ] || { echo "no $rel in arm"; exit 1; }; cp "$src" "$P/arms/cand/$rel";; esac; done
# both arms, AFTER overlays (a candidate run_gap/planner gets it too): run_gap, planner and op_start use the arm's
# level2 + op_start instead of the runner's live files (arm_patch.py; fails if an anchor moved)
for a in base cand; do python3 "$S/arm_patch.py" "$P/arms/$a" || exit 1; done
cp "$S/run_one.sh" "$S/compare.py" "$S/part_run.sh" "$S/arm_patch.py" "$P/"
# EXTRA_GROUPS=file (sid<TAB>k<TAB>family<TAB>note): request-specific target groups appended to the fixed suite
# SUITE_GROUPS=file replaces the fixed suite (target-only jobs); ARMS="arm:label ..." (default "base:base cand:cand base:base2")
cat "${SUITE_GROUPS:-$S/groups.tsv}" ${EXTRA_GROUPS:+"$EXTRA_GROUPS"} > "$P/groups.tsv"
cut -f1 "$P/groups.tsv" | sort -u | while read -r sid; do
  gcloud storage cp -q -r "gs://rss-frozen1000-sync/level2gap/graphs/$sid" "$P/graphs/" 2>/dev/null
  [ -f "$P/graphs/$sid/workflow.json" ] || case " ${GRAPH_OVERRIDES:-} " in *" $sid="*) ;; *) echo "no graph $sid"; exit 1;; esac
done
# GRAPH_OVERRIDES="sid=dir ...": a request's own graph for a target scene (both arms use it), recorded in GRAPHS.txt
for go in ${GRAPH_OVERRIDES:-}; do gs=${go%%=*}; gd=${go#*=}; [ -f "$gd/workflow.json" ] || { echo "override $gs: no workflow.json"; exit 1; }
  rm -rf "$P/graphs/$gs"; cp -r "$gd" "$P/graphs/$gs"; echo "$gs override $(md5sum < "$gd/workflow.json" | cut -c1-8)" >> "$P/GRAPHS.txt"; done
# manifest of md5s
( cd "$P/arms" && for a in base cand; do for f in doab_eval.py level1.py level2/level2.py level2/mech_runtime.py level2/planner.py \
  level2/primitives.py level2/planner_lib.py level2gap/mech_prims.py level2gap/gap_connector.py level2gap/run_gap.py level2gap/routine_gap.py level2gap/ext_patches.py op_start.py; do
  echo "$a $f $(md5sum < $a/$f | cut -c1-8)"; done; done ) > "$P/MD5S.txt"
# parts: round-robin groups; per group the three runs are adjacent (same load/time)
# order inside a part: two DIFFERENT groups run side by side (xargs -P 2); the same group's arms never overlap, because
# two concurrent bucket fetches of one twin collide in gcloud's rsync temp files (82cf3ed5 gate: 019febf0 g0 lost both arms)
i=0; while IFS=$'\t' read -r sid k rest; do p=$(( i % NP )); i=$((i+1)); echo "$sid $k" >> "$P/grp$p.txt"; done < "$P/groups.tsv"
for p in $(seq 0 $((NP-1))); do mapfile -t G < "$P/grp$p.txt"; for ((j=0; j<${#G[@]}; j+=2)); do
  for arm_lab in ${ARMS:-base:base cand:cand base:base2}; do set -- ${arm_lab/:/ }
    for g in "${G[j]}" ${G[j+1]:+"${G[j+1]}"}; do echo "$1 $g $2" >> "$P/part$p.txt"; done; done; done; rm "$P/grp$p.txt"; done
cd "$W" && tar czf "$JOB.tgz" -C "$P" . && SUM=$(md5sum < "$JOB.tgz" | cut -d' ' -f1)
[ "${POST:-1}" = 1 ] && gcloud storage cp -q "$JOB.tgz" "$B/inputs/evaluator2/$JOB/$JOB.tgz"
for p in $(seq 0 $((NP-1))); do n=$(wc -l < "$P/part$p.txt"); id=${JOB}_p$p
cat > "$W/${PRIO}_evaluator2_$id.md" <<EOF
# Job ${PRIO}_evaluator2_$id  (owner evaluator2 @ l4i, via coordinator)
Runner: bash
Timeout: 420
Result: self
Success: gsutil -q stat $B/out/evaluator2/$id/RESULT.md
Purpose: Level 2 regression suite gate $JOB part $p: $((n/3)) groups x 3 runs (base, cand, base again for A/A noise).
Est: $n run_gap runs, at most 2 Isaac runs at once (xargs -P 2), ~10 min median each -> ~$(( n * 10 / 2 )) min.
Self-contained (toolkit pinning): arms/{base,cand} are full isaac_doab copies inside the job dir (PYTHONPATH + LEVEL2GAP_L2/HARNESS
point there); reads the runner's Isaac (~/rss/isaac), robosimstudio venv and gap_src read-only; writes only under the job dir.
Idempotent: Setup and Run start clean.
## Setup
gsutil -q cp $B/inputs/evaluator2/$JOB/$JOB.tgz .
test "\$(md5sum < $JOB.tgz | cut -d' ' -f1)" = $SUM
rm -rf pkg && mkdir pkg && tar xzf $JOB.tgz -C pkg
## Run
bash pkg/part_run.sh $id $p
## Output
Uploaded by pkg/part_run.sh to $B/out/evaluator2/$id/: ${id}_out.tgz and RESULT.md (first line '# $id DONE|FAILED').
EOF
if [ "${POST:-1}" = 1 ]; then gcloud storage cp -q "$W/${PRIO}_evaluator2_$id.md" "$B/queue/${PRIO}_evaluator2_$id.md"; echo "POSTED $id runs=$n"; else echo "BUILT (not posted) $id runs=$n"; fi; done
echo "pkg md5 $SUM size $(du -h "$W/$JOB.tgz" | cut -f1)"; cat "$P/MD5S.txt" | awk '{print $1,$2,$3}' | paste - - - - | head -12

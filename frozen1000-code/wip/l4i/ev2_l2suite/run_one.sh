#!/bin/bash
# evaluator2 Level 2 regression suite: one group on one arm. usage: run_one.sh <arm> <sid> <k> [label]   (any cwd)
# label (default = arm) names the output dir, so the same arm can run twice (A/A noise check).
# Arm dir <P>/arms/<arm>/ is a self-contained isaac_doab copy (top-level .py + level2/ + level2gap/); graphs are pinned in <P>/graphs/<sid>.
# Writes ONLY under <P>/jobs/<label>/<sid>__g<k>/.
arm=$1; sid=$2; k=$3; lab=${4:-$1}; P=$(cd "$(dirname "$0")"; pwd); A=$P/arms/$arm; J=$P/jobs/$lab/${sid}__g$k
mkdir -p "$J/root" "$J/live" "$J/tmp"; rm -rf "$J/graph"; cp -r "$P/graphs/$sid" "$J/graph"
m() { md5sum < "$1" | cut -c1-8; }
echo "start $(date -u +%FT%TZ) host $(hostname) load $(cut -d' ' -f1 /proc/loadavg) arm $arm level2 $(m $A/level2/level2.py) mech_runtime $(m $A/level2/mech_runtime.py) mech_prims $(m $A/level2gap/mech_prims.py) run_gap $(m $A/level2gap/run_gap.py) op_start $(m $A/op_start.py) graph $(m $J/graph/workflow.json) doab_eval $(m $A/doab_eval.py) level1 $(m $A/level1.py)" > "$J/run.out"
t0=$(date +%s)
# stagger starts: concurrent runs of the SAME group would fetch the same twin at once and collide in gcloud's rsync temp
# files (82cf3ed5 gate). Hold a start lock for STAGGER_S (default 90 s) so runs start at least that far apart.
( flock 9; sleep ${STAGGER_S:-90} ) 9>"$P/.start.lock"
t0=$(date +%s)
cd "$A/level2gap" && PYTHONPATH=$A OP_START_DIR=$A TMPDIR=$J/tmp LEVEL2GAP_L2=$A/level2 LEVEL2GAP_HARNESS=$A/level2/level2.py \
  LEVEL2GAP_ROOT=$J/root LEVEL2GAP_LIVE=$J/live nice -n 5 \
  $HOME/rss/robosimstudio/.venv/bin/python "$A/level2gap/run_gap.py" "$sid" "$k" --graph "$J/graph" --repeats 1 > "$J/run.log" 2>&1
rc=$?
echo "end $(date -u +%FT%TZ) rc $rc wall_s $(( $(date +%s) - t0 ))" >> "$J/run.out"
tail -1 "$J/run.log" | cut -c1-800 >> "$J/run.out"
echo JOBDONE >> "$J/run.out"

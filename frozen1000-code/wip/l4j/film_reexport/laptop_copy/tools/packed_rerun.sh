#!/bin/bash
# packed_rerun.sh <sid>: wait until fixer 1 republishes the low-stretch packed goal (pack_sim_result.json with
# edge_ratio_vs_flat_rest), then replay it on the film export variants: default, flat rest bend, unpatched.
S=$1; R=~/rss/film_reexport; A=${2:-gs://rss-frozen1000-sync/fixes_staged/$S/a1}; G=$R/packed_$S; mkdir -p $G
until gsutil cat $A/pack_sim_result.json 2>/dev/null | grep -q edge_ratio_vs_flat_rest; do sleep 120; done
rm -f $G/*; gsutil -q -m cp "$A/*.json" "$A/*.npy" $G/
GOAL=$(ls $G/goal*.json | grep -v neg | head -1)
cd $R; export DOAB_ISAAC_SLOTS=8 FR_GOAL=$GOAL
bash tools/variant_l1.sh $S pk2_default film & bash tools/variant_l1.sh $S pk2_flat film --cloth-rest-bend flat &
bash tools/variant_l1.sh $S pk2_shared shared & wait
echo "PKREDONE $S"

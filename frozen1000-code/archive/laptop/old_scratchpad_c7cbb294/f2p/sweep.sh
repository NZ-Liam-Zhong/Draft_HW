#!/bin/bash
# sweep.sh TAG SIDE LEANS [CLEAR] [GAP] : fixer2p e77b goal variant -> goal4 -> settle once (6 s) -> L1 on settled -> readback
D=~/rss/fixes2/E/eval_1__e77b8baf86e146188f6bf05daa75271f; S=$D/staged; P=~/rss/isaac/bin/python; T=~/rss/fixes2/f2p; O=$D/f2p
cd $D; tag=$1
$P $T/e77b_goal4.py $S $D/f2m/goal_g3_15_settled.json $O/goal_$tag.json $2 $3 ${4:-0.0005} ${5:-0} 2>&1 | grep -v Warn | tail -1 > $O/$tag.gen
python3 ~/rss/fixes2/f2k/settle_goal.py $D $O/goal_$tag.json $O $tag > $O/$tag.settle 2>&1
bash ~/rss/fixes2/f2k/l1b.sh $S $O/goal_${tag}_settled.json $O/l1_$tag
{ echo "== $tag $2 $3"; cat $O/$tag.settle; python3 ~/rss/fixes2/f2k/e77b_rd.py $O/l1_$tag 2>&1;
  $P $T/e77b_pa.py $S $O/goal_${tag}_settled.json 2>&1 | grep -v Warn; } > $O/$tag.sum

#!/bin/bash
F=~/rss/fixes/f7c/tools; T=$F/pack_var2.sh
D=egoinfinity__d678405760db4f82855fd276fce34f86; A=egoinfinity__77a9ce61eed145f58b82feb627697e8c
for S in $D $A; do $F/exp_pair.sh $S twin
  $T $S exp_old twin n1 exp_old '{}'
  $T $S exp_new twin n1 exp_new '{}'
done
echo CHAIN9_DONE

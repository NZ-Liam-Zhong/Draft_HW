#!/bin/bash
T=~/rss/fixes/f7c/tools/pack_var2.sh
D=egoinfinity__d678405760db4f82855fd276fce34f86; A=egoinfinity__77a9ce61eed145f58b82feb627697e8c
$T $A acc_bundle twin n1 base '{}'
DOAB=$HOME/rss/fixes/f7c/doab_hull $T $D acc_bundle twin n1 base_hull '{}'
echo CHAIN7_DONE

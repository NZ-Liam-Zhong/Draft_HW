#!/bin/bash
export DOAB=$HOME/rss/fixes/f7c/doab_hull
T=~/rss/fixes/f7c/tools/pack_var.sh
$T fix_hull '{"film":"bag_","iters":64,"rest":"restShapeDefault","mat":{"youngsModulus":2e8,"poissonsRatio":0.4,"surfaceBendStiffness":4.72e7}}'
$T it128_hull '{"film":"bag_","iters":128}'
echo CHAIN6_DONE

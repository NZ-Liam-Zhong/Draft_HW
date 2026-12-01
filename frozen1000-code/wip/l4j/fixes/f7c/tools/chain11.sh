#!/bin/bash
export DOAB=$HOME/rss/fixes/f7c/doab_hull
T=~/rss/fixes/f7c/tools/pack_var.sh
$T fixflat_hull '{"film":"bag_","iters":64,"mat":{"youngsModulus":2e8,"poissonsRatio":0.4,"surfaceBendStiffness":4.72e7}}'
echo CHAIN11_DONE

#!/bin/bash
T=~/rss/fixes/f7c/tools/pack_var.sh
NS='"physxDeformableBody:sleepThreshold":["float",0],"physxDeformableBody:settlingDamping":["float",0]'
$T nosleep "{\"film\":\"bag_\",\"fattrs\":{$NS}}"
$T it128ns "{\"film\":\"bag_\",\"iters\":128,\"fattrs\":{$NS}}"
$T it255ns "{\"film\":\"bag_\",\"iters\":255,\"fattrs\":{$NS}}"
echo CHAIN4_DONE

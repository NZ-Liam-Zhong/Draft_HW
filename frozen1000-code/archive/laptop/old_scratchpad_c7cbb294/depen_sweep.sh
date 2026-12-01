#!/bin/bash
# depen_sweep.sh <m/s> <name>...: copy each exported bundle to ~/rss/trial/depen<v>/<name>, cap every rigid body's
# physxRigidBody:maxDepenetrationVelocity at <v>, run the Isaac check. Prints old -> new. status.json untouched.
source ~/rss/runner/gpu_wait.sh
export OMNI_KIT_ACCEPT_EULA=YES CUDA_VISIBLE_DEVICES=1
V=$1; shift
for n in "$@"; do
  src=~/rss/results/$n/isaac; o=~/rss/trial/depen$V/$n; rm -rf "$o"; mkdir -p "$o"
  for f in "$src"/*; do b=$(basename "$f"); [ "$b" = scene.usda ] || [ "$b" = isaac_check.json ] || ln -s "$f" "$o/$b"; done
  ~/rss/isaac/bin/python ~/rss/runner/set_depen.py "$src/scene.usda" "$o/scene.usda" "$V" 2>/dev/null | grep "^set"
  icheck "$o" "$o.check.log"
  python3 ~/rss/runner/cmp_check.py "$src/isaac_check.json" "$o/isaac_check.json" "$n"
done
echo SWEEP_DONE

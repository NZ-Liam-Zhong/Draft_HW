cd ~/rss/fixes1x
for r in Af1 Af5; do for k in 1 2 3; do d=openaoe__raw_019fe1eb-aad4-4acd-8507-d0d1cceace02_seg_1__t0076/${r}_s$k; rm -rf $d; mkdir -p $d; cp openaoe__raw_019fe1eb-aad4-4acd-8507-d0d1cceace02_seg_1__t0076/$r/goal_GATE_FAILED.json $d/goal.json; cp openaoe__raw_019fe1eb-aad4-4acd-8507-d0d1cceace02_seg_1__t0076/$r/*_points.npy $d/
  OMNI_KIT_ACCEPT_EULA=YES timeout 1200 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $PWD/openaoe__raw_019fe1eb-aad4-4acd-8507-d0d1cceace02_seg_1__t0076/acc_bundle/isaac --twin $PWD/openaoe__raw_019fe1eb-aad4-4acd-8507-d0d1cceace02_seg_1__t0076/f1ah/tw_fine --goal $PWD/$d/goal.json --out $PWD/$d/level1 > $d/l1.log 2>&1
  echo "L1S $r $k $(grep -o "DOAB_RESULT.\{0,300\}" $d/l1.log)"; done; done
echo QAH20_DONE

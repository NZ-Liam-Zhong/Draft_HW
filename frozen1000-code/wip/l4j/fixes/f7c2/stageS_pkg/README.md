# f7c2 stageS pool package (SuperDex shell contact sampling): NOT deployed, for testing only
Base: live robosimstudio, bridge.py 03aa66e3. Only change: engines/superdex/bridge.py -> 64d8c82a (stageS).
For SuperDex shells whose median edge is more than 5x the contact radius R, the colliding samples (contact_element_type)
and the collider samples (point_cloud_collider.collider_triangle_element_type) both default to matched P1Q12 when the twin
leaves them unset. It logs an INFO line '... contact samples ...'. If the median edge is more than 12R, it logs the WARNING
'... Refine its cells ...': Q12 cannot cover those cells, so refine the twin's shell cells to <= 12R.
A per-shell param 'contact_samples' overrides the default. Kill switch: ROBOSIMSTUDIO_SHELL_SAMPLES=0.
Cost: about 2x-18x per control step, on affected shells only (8b05 mini 8x16: ~11 s/step).

## Run an export (any host with the pool runtime: ~/rss/robosimstudio venv, ~/rss/rss_real2sim_pipeline)
  gsutil -m cp -r gs://rss-frozen1000-sync/scratch/f7c2/stageS_pkg ~/stageS_pkg
  cd ~/stageS_pkg && md5sum -c MD5SUMS
  bash run_export.sh <twin_dir> <out_bundle_dir> 100 > export.log 2>&1
  grep -E 'using staged|contact samples|Refine its cells' export.log    # must show 'using staged' + samples line, no Refine warning
Then run isaac_check / level1 as usual on <out_bundle_dir>.
The script unpacks to ./pkg, links the live assets dir and runs with python -P (without -P the live package shadows the staged one).
It refuses to run if the bridge md5 or the imported robosimstudio path is wrong.

## Twin rule
Shell cell edge <= 12R (R = shell contact radius). Example: 8b05 cards with R ~0.6 mm need an edge of <= ~7 mm.
Questions/results: f7c2 (via coordinator).

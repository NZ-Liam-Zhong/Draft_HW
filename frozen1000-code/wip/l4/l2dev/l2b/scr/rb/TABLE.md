# scr: loose screws/nuts into modelled bores (no free goal spot) -> to_thread_start + screw_in
gap_connector.py 82cf3ed5 base 27f40517 (live l2tk_6d163f76). Diff scr_rb.diff (+1 method _screw_seat_route, call in pick_place on 'no free spot' with no goal).
Cluster (13 groups, baseline a5 = all 'path: no free spot'): 8/13 fetched now get past no-spot (route fires: to_thread_start used);
  all 8 then fail at grasp ('all geometric grasps collide at start' = grasp family, l2c). 0 newly strict yet; no group worse.
Regression (strict-passing random groups):
  old base fd38c9ae variant 23d6fdee: 8/8 pass_strict True (scrrs)
  rebased 82cf3ed5 on live 6d163f76: 410447 g1 True, e8ecef g6 True; f966d6 g1 True (3/3 strict on rebased)
  cluster rerun on rebased: cf84de g3 -> past no-spot, fails grasp nut_01 (same as old base); 820e36 g1 pending

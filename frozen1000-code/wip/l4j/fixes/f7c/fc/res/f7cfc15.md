# f7cfc15 DONE
host rss-pool-s15 sid egoinfinity__77a9ce61eed145f58b82feb627697e8c pkg f76cdd4eab7418fcaeb9a8ee97c7452f nl1 3 env 'RSS_SOFT_X=default RSS_FR_REST_BEND=flat' twin film_src runtime 24 min
FCDONE
md5 a4b32b189f2df8fd26c02cdefa4a7552  /home/test/rss/isaac_doab/level1.py
md5 3bed247a9cfa9fa229cb3dabf63f5300  pipe_new/rss_isaac_export/usd_export.py
md5 e6f40d997d797059b3d5fb28ac2b6f80  pipe_old/rss_isaac_export/usd_export.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe_new/rss_isaac_export/isaac_check.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe_old/rss_isaac_export/isaac_check.py
old: check ok=True tol=strict drift=5.960464477539063e-08 over=0 | L1 8/12b1 7/12b1 8/12b1 | {} unsup {}
  old fails: ['mechanism_state:seal_1', 'containment:source_band_01/bag_empty_1', 'containment:source_band_02/bag_empty_1', 'containment:source_band_05/bag_empty_2']
  old fails: ['mechanism_state:seal_1', 'containment:source_band_00/bag_empty_1', 'containment:source_band_01/bag_empty_1', 'containment:source_band_02/bag_empty_1', 'containment:source_band_05/bag_empty_2']
  old fails: ['mechanism_state:seal_1', 'containment:source_band_01/bag_empty_1', 'containment:source_band_02/bag_empty_1', 'containment:source_band_05/bag_empty_2']
new: check ok=True tol=strict drift=5.960464477539063e-08 over=0 | L1 6/12b2 5/12b2 5/12b2 | {'cloth_superdex_rest_shape': 9, 'cloth_superdex_iterations': 9, 'cloth_superdex_shell_material': 9} unsup {}
  new fails: ['mechanism_state:seal_1', 'containment:source_band_01/bag_empty_1', 'containment:source_band_02/bag_empty_1', 'containment:source_band_03/bag_empty_2', 'containment:source_band_04/bag_empty_2', 'containment:source_band_05/bag_empty_2']
  new fails: ['mechanism_state:seal_1', 'containment:source_band_00/bag_empty_1', 'containment:source_band_01/bag_empty_1', 'containment:source_band_02/bag_empty_1', 'containment:source_band_03/bag_empty_2', 'containment:source_band_04/bag_empty_2', 'containment:source_band_05/bag_empty_2']
  new fails: ['mechanism_state:seal_1', 'containment:source_band_00/bag_empty_1', 'containment:source_band_01/bag_empty_1', 'containment:source_band_02/bag_empty_1', 'containment:source_band_03/bag_empty_2', 'containment:source_band_04/bag_empty_2', 'containment:source_band_05/bag_empty_2']

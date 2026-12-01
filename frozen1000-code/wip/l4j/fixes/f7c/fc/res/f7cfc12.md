# f7cfc12 DONE
host rss-pool-s7 sid egoinfinity__00be8c5b61e74e00a2a598187f1d63e3 pkg f76cdd4eab7418fcaeb9a8ee97c7452f nl1 1 env 'RSS_FR_REST_BEND=flat' twin film_src runtime 12 min
FCDONE
md5 a4b32b189f2df8fd26c02cdefa4a7552  /home/test/rss/isaac_doab/level1.py
md5 3bed247a9cfa9fa229cb3dabf63f5300  pipe_new/rss_isaac_export/usd_export.py
md5 e6f40d997d797059b3d5fb28ac2b6f80  pipe_old/rss_isaac_export/usd_export.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe_new/rss_isaac_export/isaac_check.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe_old/rss_isaac_export/isaac_check.py
old: check ok=True tol=strict drift=6.098536884845673e-06 over=0 | L1 9/15 | {} unsup {}
  old fails: ['containment:case_1/bag_1', 'containment:bag_1/white_bin', 'containment:case_2/bag_2', 'containment:bag_2/white_bin', 'containment:case_3/bag_3', 'containment:bag_3/white_bin']
new: check ok=True tol=strict drift=1.1015668294691124e-05 over=0 | L1 9/15 | {'cloth_superdex_rest_shape': 6, 'cloth_superdex_iterations': 6, 'cloth_superdex_shell_material': 6} unsup {}
  new fails: ['containment:case_1/bag_1', 'containment:bag_1/white_bin', 'containment:case_2/bag_2', 'containment:bag_2/white_bin', 'containment:case_3/bag_3', 'containment:bag_3/white_bin']

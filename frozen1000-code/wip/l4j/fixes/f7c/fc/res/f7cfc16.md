# f7cfc16 DONE
host rss-pool-s6 sid egoinfinity__91ab9c2539bd46ebaf0843b5df371dbd pkg f76cdd4eab7418fcaeb9a8ee97c7452f nl1 1 env 'RSS_SOFT_UNCAP=off RSS_FR_REST_BEND=auto' twin film_src runtime 21 min
FCDONE
md5 a4b32b189f2df8fd26c02cdefa4a7552  /home/test/rss/isaac_doab/level1.py
md5 3bed247a9cfa9fa229cb3dabf63f5300  pipe_new/rss_isaac_export/usd_export.py
md5 e6f40d997d797059b3d5fb28ac2b6f80  pipe_old/rss_isaac_export/usd_export.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe_new/rss_isaac_export/isaac_check.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe_old/rss_isaac_export/isaac_check.py
old: check ok=True tol=strict drift=0.0060277173174177285 over=0 | L1 14/18 | {} unsup {}
  old fails: ['containment:capsule_base_1/zip_bag_1', 'containment:zip_bag_1/packaged_pile', 'containment:capsule_base_2/zip_bag_2', 'containment:zip_bag_2/packaged_pile']
new: check ok=True tol=strict drift=0.0037475133020811336 over=0 | L1 14/18 | {'cloth_superdex_rest_shape': 9, 'cloth_superdex_iterations': 9, 'cloth_superdex_shell_material': 9} unsup {}
  new fails: ['containment:capsule_base_1/zip_bag_1', 'containment:zip_bag_1/packaged_pile', 'containment:capsule_base_2/zip_bag_2', 'containment:zip_bag_2/packaged_pile']

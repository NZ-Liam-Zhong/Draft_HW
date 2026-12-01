# f7cfc20 DONE
host rss-pool-s9 sid openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2 pkg f76cdd4eab7418fcaeb9a8ee97c7452f nl1 1 env 'RSS_FR_REST_BEND=flat' twin film_src runtime 27 min
FCDONE
md5 a4b32b189f2df8fd26c02cdefa4a7552  /home/test/rss/isaac_doab/level1.py
md5 3bed247a9cfa9fa229cb3dabf63f5300  pipe_new/rss_isaac_export/usd_export.py
md5 e6f40d997d797059b3d5fb28ac2b6f80  pipe_old/rss_isaac_export/usd_export.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe_new/rss_isaac_export/isaac_check.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe_old/rss_isaac_export/isaac_check.py
old: check ok=False tol=fail drift=0.19858808112877235 over=2 | L1 1/6ub3 | {} unsup {}
  old fails: ['containment:red_device/packing_bag', 'containment:spring_cord/packing_bag', 'containment:packing_bag/finished_region', 'distance:adhesive_label/red_device', 'mechanism_state:packing_bag_seal']
new: check ok=True tol=relaxed drift=3.427275599465915e-05 over=0 | L1 1/6ub3 | {'cloth_superdex_rest_shape': 98, 'cloth_superdex_iterations': 98, 'cloth_superdex_shell_material': 98} unsup {}
  new fails: ['containment:red_device/packing_bag', 'containment:spring_cord/packing_bag', 'containment:packing_bag/finished_region', 'distance:adhesive_label/red_device', 'mechanism_state:packing_bag_seal']

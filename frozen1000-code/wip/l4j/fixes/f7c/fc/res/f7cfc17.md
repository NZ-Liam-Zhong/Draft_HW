# f7cfc17 DONE
host rss-pool-s8 sid egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084 pkg f76cdd4eab7418fcaeb9a8ee97c7452f nl1 1 env 'RSS_FR_REST_BEND=flat' twin film_src runtime 55 min
FCDONE
md5 a4b32b189f2df8fd26c02cdefa4a7552  /home/test/rss/isaac_doab/level1.py
md5 3bed247a9cfa9fa229cb3dabf63f5300  pipe_new/rss_isaac_export/usd_export.py
md5 e6f40d997d797059b3d5fb28ac2b6f80  pipe_old/rss_isaac_export/usd_export.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe_new/rss_isaac_export/isaac_check.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe_old/rss_isaac_export/isaac_check.py
old: check ok=True tol=strict drift=0.0012641120609577358 over=0 | L1 6/21 | {} unsup {}
  old fails: ["containment:bag_1/{'ranges': [-0.194, 0.074, 0.194, 0.388], 'z_range': [0.008, 0.23]}", 'containment:band_01/bag_1', 'containment:band_02/bag_1', 'containment:band_03/bag_1', 'containment:band_04/bag_1', "containment:bag_2/{'ranges': [-0.194, 0.074, 0.194, 0.388], 'z_range': [0.008, 0.23]}", 'containment:band_05/bag_2', 'containment:band_06/bag_2', 'containment:band_07/bag_2', 'containment:band_08/bag_2', "containment:bag_3/{'ranges': [-0.194, 0.074, 0.194, 0.388], 'z_range': [0.008, 0.23]}", 'containment:band_09/bag_3']
new: check ok=True tol=strict drift=0.0016356343203260584 over=0 | L1 8/21 | {'cloth_superdex_rest_shape': 10, 'cloth_superdex_iterations': 10, 'cloth_superdex_shell_material': 10} unsup {}
  new fails: ['containment:band_01/bag_1', 'containment:band_02/bag_1', 'containment:band_03/bag_1', 'containment:band_04/bag_1', 'containment:band_05/bag_2', 'containment:band_06/bag_2', 'containment:band_07/bag_2', 'containment:band_08/bag_2', 'containment:band_09/bag_3', 'containment:band_10/bag_3', 'upright:bag_1/sewn_bottom_to_mouth', 'upright:bag_2/sewn_bottom_to_mouth']

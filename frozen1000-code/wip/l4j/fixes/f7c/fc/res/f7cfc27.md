# f7cfc27 DONE
host rss-pool-s2 sid egoinfinity__84d6a129f48e4aea8a256564a738e8db pkg f76cdd4eab7418fcaeb9a8ee97c7452f nl1 1 env 'RSS_SOFT_UNCAP=off' twin film_src runtime 100 min
FCDONE
md5 a4b32b189f2df8fd26c02cdefa4a7552  /home/test/rss/isaac_doab/level1.py
md5 3bed247a9cfa9fa229cb3dabf63f5300  pipe_new/rss_isaac_export/usd_export.py
md5 e6f40d997d797059b3d5fb28ac2b6f80  pipe_old/rss_isaac_export/usd_export.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe_new/rss_isaac_export/isaac_check.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe_old/rss_isaac_export/isaac_check.py
old: check ERR [Errno 2] No such file or directory: '/home/test/rss/pool/f7cfc27/old/isaac/isaac_check.json' | L1 1/3 | {} unsup {}
  old fails: ["containment:foam_insert_1/{'ranges': [0.14, 0.07, 0.35, 0.3], 'z_range': [0.012, 0.12]}", "containment:outer_case_1/{'ranges': [-0.17, 0.07, 0.015, 0.31], 'z_range': [0.012, 0.13]}"]
new: check ok=True tol=strict drift=0.010625151151356798 over=0 | L1 1/3u | {'cloth_superdex_rest_shape': 2, 'cloth_superdex_iterations': 2, 'cloth_superdex_shell_material': 2} unsup {}
  new fails: ["containment:foam_insert_1/{'ranges': [0.14, 0.07, 0.35, 0.3], 'z_range': [0.012, 0.12]}", "containment:outer_case_1/{'ranges': [-0.17, 0.07, 0.015, 0.31], 'z_range': [0.012, 0.13]}"]

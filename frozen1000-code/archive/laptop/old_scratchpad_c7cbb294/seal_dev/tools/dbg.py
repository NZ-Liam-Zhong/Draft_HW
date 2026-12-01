import sys, numpy as np
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2]]
exec(open("tools/overlap.py").read().split("strips = []")[0])
for p in ("/root/Mechanisms/seal_3/top_0", "/root/Mechanisms/seal_4/bottom_0", "/root/Mechanisms/seal_4/top_0", "/root/Mechanisms/seal_5/bottom_0"):
    c, R, h = obb(p); print(p, "c", np.round(c, 4), "half", np.round(h, 5), "n(axis z)", np.round(R[:, 2], 3), "along", np.round(R[:, 0], 3))

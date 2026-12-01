import sys, math, numpy as np
sys.argv=["x","planner_lib.py"]; exec(open("harness.py").read().split("for k, P in S.items():")[0])
orig = G["_wedge_side"]; hits = []
def spy(iu, iv, iw, v0, v1, width):
    r = orig(iu, iv, iw, v0, v1, width)
    if r: hits.append((round(width,4), round(float(np.ptp(iu)),3), round(float(np.ptp(iw)),3), len(iu)))
    return r
G["_wedge_side"] = spy
for k in ["card", "tray", "block5", "bottle_lying"]:
    P = S[k]; G["local_points"] = lambda n, P=P: P; hits.clear(); G["grasp_candidates"](k)
    from collections import Counter; print(k, Counter(hits).most_common(6))

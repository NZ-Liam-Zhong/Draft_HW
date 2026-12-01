import sys, numpy as np
from pxr import Usd
st = Usd.Stage.Open(sys.argv[1])
att = st.GetPrimAtPath("/root/Deformables/adhesive_label_bonded_housing_attachment")
L = np.array(att.GetAttribute("omniphysics:localPositionsSrc1").Get()) * 1e3
lo, hi = np.array([-31.5, -15.3, -6.21]), np.array([31.5, 15.3, 6.21])
# signed distance to the box (negative inside)
q = np.abs(L - (lo + hi) / 2) - (hi - lo) / 2
sd = np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0)
for i in np.argsort(sd)[:12]: print(i, np.round(L[i], 2), "sd_mm", round(float(sd[i]), 3))
print("n inside (<0)", int((sd < 0).sum()), "n < 0.5 mm", int((sd < 0.499).sum()), "of", len(L))

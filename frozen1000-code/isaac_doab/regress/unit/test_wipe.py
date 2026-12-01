import sys, types, numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
class S: pass
def mk():
    s = S(); s.last = None
    gx, gy = np.meshgrid(np.linspace(0, 0.1, 21), np.linspace(0, 0.05, 11))
    top = np.c_[gx.ravel(), gy.ravel(), np.full(gx.size, 0.80)]
    bottom = top.copy(); bottom[:, 2] = 0.75
    dev = np.r_[top, bottom]
    s.points = lambda n, full=False: dev
    s.deformable_of = lambda n: "/cloth" if n == "cloth" else None
    return s
def cloth_at(x0, z=0.802):
    gx, gy = np.meshgrid(np.linspace(x0, x0 + 0.03, 7), np.linspace(-0.005, 0.055, 13))
    return np.c_[gx.ravel(), gy.ravel(), np.full(gx.size, z)]
s = mk(); cov = 0
for x0 in np.arange(-0.02, 0.11, 0.01):
    s.deform_points = (lambda P: (lambda p: P))(cloth_at(x0))
    cov, det = de.Scene._value(s, "wiped_with", {"a": "cloth", "b": "dev"})
print("WIPETEST full sweep coverage", round(cov, 3), "PASS" if cov >= 0.95 else "FAIL")
s2 = mk(); s2.deform_points = lambda p: cloth_at(0.2)
c2, _ = de.Scene._value(s2, "wiped_with", {"a": "cloth", "b": "dev"})
print("WIPETEST cloth beside the device", round(c2, 3), "PASS" if c2 == 0 else "FAIL")
s3 = mk(); s3.deform_points = lambda p: cloth_at(0.03, z=0.85)
c3, _ = de.Scene._value(s3, "wiped_with", {"a": "cloth", "b": "dev"})
print("WIPETEST cloth hovering 5 cm above", round(c3, 3), "PASS" if c3 == 0 else "FAIL")

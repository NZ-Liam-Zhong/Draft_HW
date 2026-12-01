import json, sys, numpy as np
sp = json.load(open(sys.argv[1])); g = json.load(open(sys.argv[2])); AX = json.load(open(sys.argv[3]))
R0 = np.array([-0.36116, -0.22302, 0.572])
ring = {"Torus_048": (-0.099, -0.202, 0.208), "Torus_056": (-0.053, -0.129, 0.208), "Torus_064": (-0.008, -0.056, 0.208),
        "Torus_072": (0.045, 0.029, 0.208), "Torus_080": (0.091, 0.102, 0.208), "Torus_088": (0.136, 0.175, 0.208), "Torus_082": (0.091, 0.102, 0.036)}
def R(q):
    x, y, z, w = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
for i, rn in g["rings"].items():
    b = f"/World/asset_{int(i):04d}/authored/base_link"; f = sp["final"][b]; c = R0 + ring[rn]
    p = np.array(f[:3]) - c; up = R(f[3:]) @ np.array(AX[str(i)])
    s = sp["series"][b]; mv = np.linalg.norm(np.array(s[-1]) - np.array(s[-2])) if s[-2] else -1
    print(i, rn, "dxy %.1f mm" % (1000 * np.hypot(*p[:2])), "z-ringtop %+.1f mm" % (1000 * (p[2] - 0.003)), "up %.3f" % up[2], "last0.5s move %.1f mm" % (1000 * mv))

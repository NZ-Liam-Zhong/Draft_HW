import sys, math, numpy as np
src = open(sys.argv[1]).read().split("\ndef pick_place(")[0]
class W:
    paths = {}; scene=None
    def pose(self, n): return (0,0,0), (0,0,0,1)
G = {"world": W(), "log": print, "math": math, "STROKE": 0.085,
     "yaw_quat": lambda d: (0,0,math.sin(math.radians(d)/2), math.cos(math.radians(d)/2)),
     "quat_yaw_deg": lambda q: math.degrees(2*math.atan2(q[2], q[3])), "grippers": [], "g": None}
exec(compile(src, "pl", "exec"), G)
def box(lo, hi, sp=None):
    lo, hi = np.array(lo), np.array(hi)
    g_ = [np.linspace(lo[i], hi[i], max(2, min(40, int((hi[i]-lo[i])/0.005)+1))) for i in range(3)]
    X,Y,Z = np.meshgrid(*g_, indexing="ij"); P = np.stack([X.ravel(),Y.ravel(),Z.ravel()],1)
    on = np.zeros(len(P),bool)
    for i in range(3): on |= np.isclose(P[:,i],lo[i])|np.isclose(P[:,i],hi[i])
    return P[on]
def cyl(r, L, z0, n=4000, rs=np.random.RandomState(1)):  # lying along x
    t = rs.rand(n)*2*np.pi; x = rs.rand(n)*L - L/2
    return np.c_[x, r*np.cos(t), z0 + r + r*np.sin(t)]
def tray(): # 30x20x4 cm open tray, 3 mm walls, floor
    P = [box((-.15,-.10,0),(.15,.10,.003))]
    P += [box((-.15,-.10,0),(-.147,.10,.04)), box((.147,-.10,0),(.15,.10,.04)), box((-.15,-.10,0),(.15,-.097,.04)), box((-.15,.097,0),(.15,.10,.04))]
    return np.vstack(P)
S = {"cube44": box((-.22,-.205,0),(.22,.205,.36)), "block5": box((-.025,-.04,0),(.025,.04,.06)),
     "pencil": cyl(0.003, 0.17, 0.0), "bottle_lying": cyl(0.035, 0.25, 0.0), "can_up": None, "tray": tray(),
     "card": box((-.043,-.027,0),(.043,.027,.0008)), "tagpin": np.vstack([box((-.013,-.013,0),(.013,.013,.002)), box((-.00175,-.00175,.002),(.00175,.00175,.007))]), "slab6": box((-.04,-.07,0),(.04,.07,.006)), "plate3": box((-.02,-.02,0),(.02,.02,.003))}
t = np.random.RandomState(2).rand(4000)*2*np.pi; zz = np.random.RandomState(3).rand(4000)*0.12
import re,zlib,base64
def real(fn):
    t=open(fn).read(); c=np.array(eval(re.search(r' c (\[[^\]]*\])',t).group(1)))
    p=np.frombuffer(zlib.decompress(base64.b64decode(t.split(' b64 ')[1].split()[0])),dtype=np.int16).reshape(-1,3)/1e4
    return p - [0,0,p[:,2].min()]
for fn,k in (("/tmp/l2d_tp.txt","REAL_tagpin"),("/tmp/l2d_pt.txt","REAL_piletag")): S[k]=real(fn)
S["can_up"] = np.c_[0.033*np.cos(t), 0.033*np.sin(t), zz]
import itertools
G['_M'][:] = G['MARGINS'][2]
print('M', G['_M'])
for k, P in S.items():
    G["local_points"] = lambda name, P=P: P
    G["_GDBG"].clear()
    c = G["grasp_candidates"](k)
    rej = {a: b for a, b in G["_GDBG"][k].items() if a in ("wedge", "not_antipodal", "thin_bite", "below_tips")}
    print(f"{k:13s} n={len(c):4d} rej={rej} top={[ (x['kind'], x['yaw'], round(x['width'],3), round(x['tcp'][2] if 'tcp' in x else -1,4)) for x in [y for y in c if y['kind']=='top'][:4]]} ntop={sum(y['kind']=='top' for y in c)}")

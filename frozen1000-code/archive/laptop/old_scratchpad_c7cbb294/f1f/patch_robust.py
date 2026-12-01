"""fixer1f: cfg robust_normal: the bag plane refit without far-off points (GX011440's sewn bag has a 48 mm standing
mouth strip that tilted the PCA plane 4.6 deg, so top/bottom layers 2.2 mm apart were mis-split)."""
import sys
p = sys.argv[1]
s = open(p).read()
old = '''        e1 = v_[:, 2]
        e2 = np.cross(n, e1)
'''
new = '''        e1 = v_[:, 2]
        if cfg.get("robust_normal"):
            for _ in range(4):
                h_ = (F - c0) @ n
                keep = np.abs(h_) <= 3.0 * float(np.median(np.abs(h_))) + 1e-4
                c0 = F[keep].mean(0)
                w_, v_ = np.linalg.eigh((F[keep] - c0).T @ (F[keep] - c0))
                n = v_[:, 0] * (1 if v_[2, 0] >= 0 else -1)
                e1 = v_[:, 2]
            res.setdefault("robust_normal", {})[bag] = {"kept": int(keep.sum()), "of": len(F), "normal": np.round(n, 4).tolist()}
        e2 = np.cross(n, e1)
'''
assert s.count(old) == 1
s = s.replace(old, new)
open(p, "w").write(s)
print("patched3")

# fixer1ao: add the assembly footprint centre/size (housing box + cord element samples + label, housing frame) to a cord json.
# usage: asm_1ao.py geo.npz cord.json
import sys, json, numpy as np
G = np.load(sys.argv[1], allow_pickle=True); C = json.load(open(sys.argv[2])); Hi = np.linalg.inv(G["H"])
X = []
for i, Ml in enumerate(C["seg_local_M"]):
    Mw = np.asarray(G["seg_M"][i], float); B = np.linalg.inv(Mw); s = np.asarray(G["seg_samples"][i], float)
    sb = (B[:3, :3] @ s.T).T + B[:3, 3]; Ml = np.array(Ml); X.append((Ml[:3, :3] @ sb.T).T + Ml[:3, 3])
lab = (Hi[:3, :3] @ G["label_world"].T).T + Hi[:3, 3]
Z = np.concatenate(X + [np.array([[-.0315, -.0153, -.00621], [.0315, .0153, .00621]]), lab])
lo, hi = Z.min(0), Z.max(0)
C["asm_centre"] = [float((lo[0] + hi[0]) / 2), float((lo[1] + hi[1]) / 2)]; C["asm_size_mm"] = [float(v) for v in np.round((hi - lo) * 1000, 1)]
json.dump(C, open(sys.argv[2], "w")); print("asm centre mm", np.round(np.array(C["asm_centre"]) * 1000, 1), "size mm", C["asm_size_mm"])

"""goal78.py AXES.json OUT [DZ] : GX011078 scripted goal (fixer2h). Each container is turned so its axis of revolution
(narrow end -> lid) points up, centred over a ring of the rebuilt wire rack, origin DZ above the ring centre, then settles.
The axis line (GEO.json 'c', from rad78.py) passes through the ring centre. Rings: top row r0, cups and tubes alternating so
neighbours' widest sections sit at different heights (4 mm gap on the 86 mm pitch); the seventh (tube) in Torus_082 (column c4,
row r2; r1/r3 left empty: the twin's 86 mm row pitch is shorter than the 113-151 mm containers)."""
import json, sys, numpy as np
GEO = json.load(open(sys.argv[1])); AX = {k: v["axis"] for k, v in GEO.items()}; out = sys.argv[2]; dz = float(sys.argv[3]) if len(sys.argv) > 3 else 0.02
R0 = np.array([-0.36116, -0.22302, 0.572])
ring = {"Torus_048": (-0.099, -0.202, 0.208), "Torus_056": (-0.053, -0.129, 0.208), "Torus_064": (-0.008, -0.056, 0.208),
        "Torus_072": (0.045, 0.029, 0.208), "Torus_080": (0.091, 0.102, 0.208), "Torus_088": (0.136, 0.175, 0.208), "Torus_082": (0.091, 0.102, 0.036)}
assign = {2: "Torus_048", 5: "Torus_056", 3: "Torus_064", 6: "Torus_072", 4: "Torus_080", 7: "Torus_088", 8: "Torus_082"}
def quat_to(a, b=np.array([0, 0, 1.0])):
    a = np.asarray(a, float) / np.linalg.norm(a); v = np.cross(a, b); c = float(a @ b)
    q = np.r_[v, 1 + c]; return (q / np.linalg.norm(q)).tolist()   # xyzw, rotates a onto b
P = {}
for i, rn in assign.items():
    q = quat_to(AX[str(i)]); x, y, z, ww = q
    Rm = np.array([[1-2*(y*y+z*z), 2*(x*y-z*ww), 2*(x*z+y*ww)], [2*(x*y+z*ww), 1-2*(x*x+z*z), 2*(y*z-x*ww)], [2*(x*z-y*ww), 2*(y*z+x*ww), 1-2*(x*x+y*y)]])
    w = R0 + np.array(ring[rn]) + [0, 0, dz] - Rm @ np.array(GEO[str(i)]["c"])
    P[f"/World/asset_{i:04d}/authored/base_link"] = [round(float(v), 5) for v in w] + [round(v, 6) for v in q]
json.dump({"poses": P, "note": "fixer2h GX011078: each container axis-up over a wire ring (r0 x6, r2 x1)", "rings": {str(k): v for k, v in assign.items()}}, open(out, "w"), indent=1)
print(json.dumps(P)[:300])

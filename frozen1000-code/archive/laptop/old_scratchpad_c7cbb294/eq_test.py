import numpy as np, sys
sys.path.insert(0, "/home/test/robosimstudio")
import importlib.util
spec = importlib.util.spec_from_file_location("routing_mod", "/home/test/robosimstudio/robosimstudio/scene/physics/routing.py")
src = open(spec.origin).read()
# exec only the pure-numpy pieces (avoid newton import)
ns = {"np": np}
start = src.index("def _rows_between"); end = src.index("def _rows_within")
exec(src[start:end], ns)
def scan(pairs, a, b):
    if pairs.size == 0 or a.size == 0 or b.size == 0: return np.zeros((0, 2), np.int32)
    return pairs[(np.isin(pairs[:,0],a)&np.isin(pairs[:,1],b))|(np.isin(pairs[:,1],a)&np.isin(pairs[:,0],b))]
rng = np.random.default_rng(0); bad = 0
for t in range(3000):
    n = int(rng.integers(1, 60)); P = int(rng.integers(0, 400))
    pairs = rng.integers(0, n, (P, 2)).astype(np.int32)
    if t % 7 == 0: pairs[:, 1] = pairs[:, 0]  # self pairs
    a = rng.integers(-2, n + 5, int(rng.integers(0, 12))).astype(np.int32)
    b = rng.integers(-2, n + 5, int(rng.integers(0, 12))).astype(np.int32)
    if t % 5 == 0: b = np.concatenate([a, b])  # overlap
    idx = ns["_PairIndex"](pairs)
    for x, y in ((a, b), (b, a), (a, a)):
        r1, r2 = scan(pairs, x, y), idx.between(x, y)
        if r1.shape != r2.shape or not np.array_equal(r1, r2) or r1.dtype != r2.dtype: bad += 1
print("mismatches", bad)
import time
P = 3_000_000; n = 3500
pairs = rng.integers(0, n, (P, 2)).astype(np.int32); idx = ns["_PairIndex"](pairs)
sets = [rng.integers(0, n, 12).astype(np.int32) for _ in range(200)]
t = time.time(); [scan(pairs, sets[i], sets[i+1]) for i in range(20)]; ts = (time.time()-t)/20
t = time.time(); [idx.between(sets[i], sets[i+1]) for i in range(199)]; ti = (time.time()-t)/199
print("per edge: scan %.4fs index %.6fs  -> 40k edges: scan %.0f min, index %.1f s" % (ts, ti, ts*40000/60, ti*40000))

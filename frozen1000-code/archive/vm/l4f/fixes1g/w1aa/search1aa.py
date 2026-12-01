"""fixer1aa: random + local search of the open-seal layer placements (numpy builder, iters=3). usage: search1aa.py base.json n seed out.jsonl"""
import json, sys, copy, random, math, numpy as np
from multiprocessing import Pool
sys.path.insert(0, ".")
import proto1aa as PR

base = json.load(open(sys.argv[1])); base["iters"] = 3
N, seed, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
KW, KT = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0, float(sys.argv[6]) if len(sys.argv) > 6 else 2.0


def score(rep):
    pen = 0.0
    pen += max(0, 1.0 - rep["strip_pair_sep_min_mm"])
    pen += max(0, 1.0 - min(rep["other_layer_film_vs_strip_mm"].values()))
    pen += max(0, 1.0 - rep["strip_vs_roller_min_m"] * 1000)
    pen += max(0, 1.0 - rep["strip_vs_carton_min_m"] * 1000)
    pen += 20 * max(0, rep["pinned_bridge_ratio_min_possible"] - 1.0)
    return rep["alloc_lp_margin_mm"] - 3 * pen - KW * max(0, rep["l1_writer_kabsch_err_max_mm"] - KT)


def ev(op):
    P = copy.deepcopy(base); P["open"] = op
    try:
        X, b, rep, E, lr, fx = PR.run(P)
    except Exception as e:  # noqa
        return {"open": op, "err": str(e)[:200], "score": -1e9}
    keep = {k: rep[k] for k in ("alloc_lp_margin_mm", "strip_pair_sep_min_mm", "other_layer_film_vs_strip_mm", "strip_vs_roller_min_m",
                                "strip_vs_carton_min_m", "l1_writer_kabsch_err_max_mm", "lp_binding", "carton_gap_min_m", "pinned_bridge_ratio_min_possible", "pinned_bridge_at")}
    return {"open": op, "score": score(rep), **keep}


def sample(rng):
    signA = rng.choice([1.0, -1.0])
    return {"B": {"dz": rng.uniform(-0.03, 0.005), "dy": rng.uniform(-0.01, 0.01), "fold0": rng.uniform(0.5, 1.45), "fold2": rng.uniform(0.5, 1.45), "hz": -0.00095},
            "A": {"sign": signA, "dz": rng.uniform(-0.005, 0.05), "dy": rng.uniform(-0.01, 0.01), "fold0": rng.uniform(0.3, 1.5), "fold2": rng.uniform(0.3, 1.5), "hz": 0.0}}


def perturb(op, rng, s):
    o = copy.deepcopy(op)
    for L in ("A", "B"):
        for k, sc in (("dz", 0.004), ("dy", 0.003), ("fold0", 0.12), ("fold2", 0.12)):
            o[L][k] += rng.gauss(0, sc * s)
    return o


if __name__ == "__main__":
    rng = random.Random(seed)
    with Pool(8) as pool:
        res = pool.map(ev, [sample(rng) for _ in range(N)])
        res.sort(key=lambda r: -r["score"])
        for rnd in range(6):
            top = res[:8]
            cand = [perturb(t["open"], rng, 1.0 / (1 + rnd)) for t in top for _ in range(12)]
            res = sorted(res + pool.map(ev, cand), key=lambda r: -r["score"])
            print("round", rnd, [round(r["score"], 2) for r in res[:5]], flush=True)
    with open(out, "w") as f:
        for r in res[:40]:
            f.write(json.dumps(r) + "\n")
    print(json.dumps(res[0]))

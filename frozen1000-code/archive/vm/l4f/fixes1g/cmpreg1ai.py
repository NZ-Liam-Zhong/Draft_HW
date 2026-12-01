# fixer1ai: byte comparison of two pack outputs (timings stripped from the json results)
import hashlib, json, sys, os, glob
def norm(o):
    if isinstance(o, dict):
        return {k: norm(v) for k, v in o.items() if not (k.startswith("t_") or k.endswith("wall_s") or k in ("wall", "elapsed_s", "out", "goal_in", "_dir"))}
    if isinstance(o, list):
        return [norm(x) for x in o]
    return o
def h(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()[:8]
a, b = sys.argv[1:3]
fa = sorted(os.path.relpath(p, a) for p in glob.glob(a + "/**/*", recursive=True) if os.path.isfile(p))
fb = sorted(os.path.relpath(p, b) for p in glob.glob(b + "/**/*", recursive=True) if os.path.isfile(p))
print("only_a", sorted(set(fa) - set(fb)), "only_b", sorted(set(fb) - set(fa)))
same, diff = 0, []
for f in sorted(set(fa) & set(fb)):
    pa, pb = f"{a}/{f}", f"{b}/{f}"
    if f.endswith(".json"):
        try:
            ja, jb = norm(json.load(open(pa))), norm(json.load(open(pb)))
            if json.dumps(ja, sort_keys=True) == json.dumps(jb, sort_keys=True):
                same += 1; continue
            diff.append((f, "json differs")); continue
        except Exception as e:
            pass
    if h(pa) == h(pb):
        same += 1
    else:
        diff.append((f, h(pa), h(pb)))
print("identical", same, "differ", diff[:20])

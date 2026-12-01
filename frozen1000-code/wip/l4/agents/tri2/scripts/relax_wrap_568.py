# runs the toolkit's level1 unchanged; only records the last rigid-body transforms it reads, dumped at exit
import sys, json, atexit
sys.path.insert(0, "/home/test/rss/isaac_doab")
import level1
LAST = {}
C = [0]
_orig_start = level1.start_app
def start_app(*a, **k):
    app = _orig_start(*a, **k)
    import omni.physx as op
    _g = op.get_physx_interface
    class P:
        def __init__(s, r): s._r = r
        def __getattr__(s, n): return getattr(s._r, n)
        def get_rigidbody_transformation(s, b):
            got = s._r.get_rigidbody_transformation(b)
            if got and got.get("ret_val"): LAST[b] = [list(map(float, got["position"])), list(map(float, got["rotation"]))]; C[0]+=1
            if C[0] % 200 == 0: dump()
            return got
    op.get_physx_interface = lambda: P(_g())
    return app
level1.start_app = start_app
def dump(): json.dump(LAST, open(sys.argv[sys.argv.index("--out") + 1] + "_final_poses.json", "w"), indent=1)
atexit.register(dump)
sys.exit(level1.main(sys.argv[1:]))

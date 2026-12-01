import sys
p = sys.argv[1]; s = open(p).read()
old = """        out = []
        for island in self.islands:
            out.append("""
new = """        out = []
        # DEV 2026-11-05: a static shape (no body) can sit in two islands, e.g. the MuJoCo world and the counter a
        # VBD tissue lies on, and SolverCoupled wants one owner per shape. Each static shape goes to the first
        # island that has it (islands come rigid-first).
        shape_body = np.asarray(self.model.shape_body.numpy()) if self.model is not None else None
        static_taken = set()
        for island in self.islands:
            shapes = [int(s) for s in island.shapes]
            if shape_body is not None:
                keep = []
                for s in shapes:
                    if shape_body[s] < 0:
                        if s in static_taken:
                            continue
                        static_taken.add(s)
                    keep.append(s)
                shapes = keep
            out.append("""
assert old in s
s = s.replace(old, new, 1)
o2 = "                    shapes=[int(s) for s in island.shapes],\n                    substeps"
assert o2 in s
s = s.replace(o2, "                    shapes=shapes,\n                    substeps", 1)
open(p, "w").write(s); print("patched")

import sys
p = sys.argv[1]; s = open(p).read()
old = """        if moved:
            pq = np.array(pq, copy=True)
            rest = np.array(rest, copy=True)
"""
new = """        reset = []
        for a, b in report.get("merged", []):
            # A body that tunnelled into another in the settle cannot be inset apart: start the one built higher where
            # it was built (its rest layout, as for an escaped body), if that start is clear of every other volume body.
            up = a if rests[a][:, 2].mean() >= rests[b][:, 2].mean() else b
            from .soft_inset import _inside, _merged

            clear = all(not _merged(rests[up], bodies[o][0], bodies[o][1]) and not _inside(rests[up], bodies[o][0], bodies[o][1]).any()
                        for o in bodies if o != up)
            if clear:
                moved[up] = rests[up]
                bodies[up] = (rests[up], bodies[up][1])
                reset.append(up)
        if report.get("merged"):
            self.counts["soft_merged_pairs"] = len(report["merged"])
            self.counts["soft_merged_reset_to_built"] = len(reset)
            self.notes.append(f"volume deformables merged into one another in the settle (tunnelled): {report['merged']}; "
                              f"started as built: {reset}" + ("" if len(reset) == len(report["merged"]) else
                                                              " (the rest left merged: their built start is not clear)"))
        if moved:
            pq = np.array(pq, copy=True)
            rest = np.array(rest, copy=True)
"""
assert s.count(old) == 1
s = s.replace(old, new)
old = """        if report["pairs"]:
            self.soft_overlap_inset = report"""
new = """        if report["pairs"] or report.get("merged"):
            self.soft_overlap_inset = report"""
assert s.count(old) == 1
s = s.replace(old, new)
open(p, "w").write(s)
print("ok")

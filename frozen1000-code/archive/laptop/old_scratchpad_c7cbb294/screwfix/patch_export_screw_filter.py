"""Exporter patch (2026-11-06): mirror RSS's screw-host contact filtering in the USD (physics:filteredPairs on the
screw body -> its host body, or its static host's prims). Apply: python3 patch_export_screw_filter.py <usd_export.py>"""
import sys
p = sys.argv[1]; t = open(p).read()
assert "screw-host" not in t
old = '''        bprim = self.stage.GetPrimAtPath(self.body_path[b])
        bprim.AddAppliedSchema("PhysxRigidBodyAPI")
        bprim.CreateAttribute("physxRigidBody:maxAngularVelocity", Sdf.ValueTypeNames.Float).Set(
            float(max(1.0e6, math.degrees(spin))))
'''
assert old in t
new = old + '''        # no contacts between the screw and its host (as in RoboSimStudio): seated, its shank lies in the host's bore,
        # which a box or hull collider does not have (screw-host filtering, 2026-11-06)
        host = self.body_path.get(a) if rigid[a] else None
        if host is None:
            ent = str(spec.a).partition("/")[0]
            cand = [pr.GetPath() for pr in self.stage.Traverse() if pr.GetName() == ent]
            host = cand[0] if cand else None
        if host is not None:
            UsdPhysics.FilteredPairsAPI.Apply(bprim).CreateFilteredPairsRel().AddTarget(Sdf.Path(str(host)))
            self.counts["screw_host_filtered"] += 1
'''
t = t.replace(old, new, 1)
open(p, "w").write(t); print("exporter patched")

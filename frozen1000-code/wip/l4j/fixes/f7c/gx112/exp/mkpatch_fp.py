# mkpatch_fp.py IN OUT : (apply AFTER mkpatch_ts.py) attached deformable <-> its rigid body FilteredPairs (coordinator 23:17Z, 84d6a129 + 019ff5d7).
import sys

src = open(sys.argv[1]).read()
old3 = """        self._tape_snaps()
"""
new3 = """        self._tape_snaps()
        self._attachment_filters()
"""
assert src.count(old3) == 1
src = src.replace(old3, new3)

old4 = """    def _articulation_break_limits(self) -> None:"""
new4 = '''    def _attachment_filters(self) -> None:
        """No contact between an attached deformable and the rigid body it is attached to (coordinator A, 2026-11-15).

        Every ``OmniPhysicsVtxXformAttachment`` from a deformable (src0: a surface or volume deformable body) to a rigid body
        (src1 with RigidBodyAPI) gets ``UsdPhysics.FilteredPairsAPI`` on the deformable naming that body. PhysX 110.4 lets an
        attached deformable that also touches its own rigid body gain momentum from nothing: 84d6a129's TPU case on its 22 g
        shell flew off at ~150 m/s in free air, 019ff5d7's label threw the 32 g device 0.3-2 m at rest (attachment + contact
        with the same body; filters by element did not help, the whole pair filter does). RoboSimStudio does not collide a
        joined part with its device either. Kept: the real material, the iteration counts.

        Limitations (recorded): a sheet peeled off can pass through the body it was stuck to (019ff5d7's label is a re-sticking
        stick: pressed back, it is not stopped by the housing's surface; the runtime's press law bonds it within reach), and big
        loads through such an attachment (squeezing the case in L2) can still self-propel in PhysX.
        """
        from pxr import Sdf, Usd, UsdPhysics


        def schemas(p) -> set:
            # the authored apiSchemas list: the OmniPhysics deformable schemas are not registered in every USD build
            lo = p.GetMetadata("apiSchemas")
            if not lo:
                return set()
            return {str(x) for x in (*lo.prependedItems, *lo.explicitItems, *lo.appendedItems)}
        pairs: dict[str, set] = {}
        for prim in self.stage.Traverse():
            if prim.GetTypeName() != "OmniPhysicsVtxXformAttachment":
                continue
            s0 = prim.GetRelationship("omniphysics:src0")
            s1 = prim.GetRelationship("omniphysics:src1")
            t0 = s0.GetTargets() if s0 else []
            t1 = s1.GetTargets() if s1 else []
            if not t0 or not t1:
                continue
            body = self.stage.GetPrimAtPath(t1[0])
            if not body or not body.HasAPI(UsdPhysics.RigidBodyAPI):
                continue  # pinned to the world / a static anchor: nothing to filter
            dp = self.stage.GetPrimAtPath(t0[0])
            while dp and dp.GetPath() != Sdf.Path.absoluteRootPath and "OmniPhysicsDeformableBodyAPI" not in schemas(dp):
                dp = dp.GetParent()
            if not dp or dp.GetPath() == Sdf.Path.absoluteRootPath:
                continue
            pairs.setdefault(str(dp.GetPath()), set()).add(str(body.GetPath()))
        for dpath, bodies in sorted(pairs.items()):
            rel = UsdPhysics.FilteredPairsAPI.Apply(self.stage.GetPrimAtPath(dpath)).CreateFilteredPairsRel()
            have = {str(t) for t in rel.GetTargets()}
            for b in sorted(bodies - have):
                rel.AddTarget(Sdf.Path(b))
                self.counts["attachment_filtered_pairs"] += 1
            self.__dict__.setdefault("attachment_filters", {})[dpath] = sorted(bodies)

    def _articulation_break_limits(self) -> None:'''
assert src.count(old4) == 1
src = src.replace(old4, new4)
open(sys.argv[2], "w").write(src)
print("ok")

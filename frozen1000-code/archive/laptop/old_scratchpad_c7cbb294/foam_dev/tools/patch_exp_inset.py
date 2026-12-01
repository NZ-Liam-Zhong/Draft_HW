import sys
p = sys.argv[1]; s = open(p).read()
old = '''        handles = self._deformable_handles()
        specs = self._specs_by_name()
        used = np.zeros(n, bool)
        simulated = 0
'''
new = '''        handles = self._deformable_handles()
        specs = self._specs_by_name()
        pq = self._inset_soft_overlaps(pq, handles, specs)
        used = np.zeros(n, bool)
        simulated = 0
'''
assert s.count(old) == 1
s = s.replace(old, new)
method = '''
    def _inset_soft_overlaps(self, pq: np.ndarray, handles: dict, specs: dict) -> np.ndarray:
        """Volume deformables that start inside one another are shrunk just clear of each other (soft_inset.py,
        dev/foam 2026-11-07): PhysX blasts interpenetrating volume deformables, and SuperDex rests soft on soft at or
        inside the surface. ``RSS_SOFT_INSET=0`` disables; ``RSS_SOFT_INSET_CLEAR_M`` sets the clearance (0.1 mm)."""
        import os as _os

        if _os.environ.get("RSS_SOFT_INSET", "1") == "0":
            return pq
        from .soft_inset import inset_overlaps

        local = -np.ones(int(self.model.particle_count), np.int64)
        bodies, parts_of = {}, {}
        for name, h in handles.items():
            parts = np.asarray(getattr(h, "particles", []), np.int64).reshape(-1)
            if not len(parts) or self._deformable_kind(h, specs.get(name), parts) != "volume":
                continue
            tets = self._tets_of(parts)
            if not len(tets):
                continue
            local[parts] = np.arange(len(parts))
            bodies[name] = (np.asarray(pq[parts], np.float64), local[tets])
            parts_of[name] = parts
        if len(bodies) < 2:
            return pq
        try:
            moved, report = inset_overlaps(bodies, float(_os.environ.get("RSS_SOFT_INSET_CLEAR_M", "1e-4")))
        except Exception as error:  # noqa: BLE001 - a diagnostic step must never fail an export
            self.notes.append(f"soft overlap inset skipped: {type(error).__name__}: {error}")
            return pq
        if moved:
            pq = np.array(pq, copy=True)
            for name, pts in moved.items():
                pq[parts_of[name]] = pts.astype(pq.dtype)
            self.counts["soft_overlap_inset_bodies"] = len(moved)
        if report["pairs"]:
            self.soft_overlap_inset = report
            self.notes.append(
                f"{report['pairs']} pair(s) of volume deformables started interpenetrating (deepest "
                f"{report['max_overlap_m'] * 1e3:.3f} mm; SuperDex rests soft on soft at or inside the surface): "
                f"{len(moved)} inset just clear (largest {max(moved and report['bodies'].values() or [0]) * 1e3:.3f} mm)"
                + (f"; left overlapping (too deep): {report['too_deep']}" if report["too_deep"] else ""))
        return pq

    def _volume_deformable(self, path, parts, pq, rest, spec) -> bool:'''
old2 = "\n    def _volume_deformable(self, path, parts, pq, rest, spec) -> bool:"
assert s.count(old2) == 1
s = s.replace(old2, method)
old3 = '''            "escaped_bodies": {self.body_path.get(i, str(i)): m for i, m in getattr(self, "escaped", {}).items()},'''
assert s.count(old3) == 1
s = s.replace(old3, old3 + '''
            "soft_overlap_inset": getattr(self, "soft_overlap_inset", {}),''')
open(p, "w").write(s)
print("ok")

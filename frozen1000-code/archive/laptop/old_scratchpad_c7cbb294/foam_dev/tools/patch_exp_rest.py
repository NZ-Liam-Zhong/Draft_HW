import sys
p = sys.argv[1]; s = open(p).read()
rep = [
("        pq = self._inset_soft_overlaps(pq, handles, specs)\n",
 "        pq, rest = self._inset_soft_overlaps(pq, rest, handles, specs)\n"),
("    def _inset_soft_overlaps(self, pq: np.ndarray, handles: dict, specs: dict) -> np.ndarray:",
 "    def _inset_soft_overlaps(self, pq: np.ndarray, rest: np.ndarray, handles: dict, specs: dict):"),
("""        if _os.environ.get("RSS_SOFT_INSET", "1") == "0":
            return pq
""", """        if _os.environ.get("RSS_SOFT_INSET", "1") == "0" and _os.environ.get("RSS_SOFT_VOLUME_REST_FIT", "1") == "0":
            return pq, rest
"""),
("""        bodies, parts_of = {}, {}""", """        bodies, parts_of, rests = {}, {}, {}"""),
("""            parts_of[name] = parts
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
""", """            parts_of[name] = parts
            rests[name] = np.asarray(rest[parts], np.float64)
        if len(bodies) < 2:
            return pq, rest
        moved, moved_rest, report = {}, {}, {"pairs": 0}
        if _os.environ.get("RSS_SOFT_INSET", "1") != "0":
            try:
                moved, moved_rest, report = inset_overlaps(
                    bodies, float(_os.environ.get("RSS_SOFT_INSET_CLEAR_M", "2e-4")), rests)
            except Exception as error:  # noqa: BLE001 - a diagnostic step must never fail an export
                self.notes.append(f"soft overlap inset skipped: {type(error).__name__}: {error}")
        if moved:
            pq = np.array(pq, copy=True)
            rest = np.array(rest, copy=True)
            for name, pts in moved.items():
                pq[parts_of[name]] = pts.astype(pq.dtype)
                if name in moved_rest:
                    rest[parts_of[name]] = moved_rest[name].astype(rest.dtype)
"""),
("""            share = float(_os.environ.get("RSS_SOFT_VOLUME_REST_SHARE", "0.45"))""",
 """            share = float(_os.environ.get("RSS_SOFT_VOLUME_REST_SHARE", "0.25"))"""),
("""                + (f"; left overlapping (too deep): {report['too_deep']}" if report["too_deep"] else ""))
        return pq
""", """                + (f"; left overlapping (too deep): {report['too_deep']}" if report["too_deep"] else ""))
        return pq, rest
"""),
]
for a, b in rep:
    assert s.count(a) == 1, a[:80]
    s = s.replace(a, b)
open(p, "w").write(s)
print("ok")

"""apply_patch02.py <usd_export.py>: per-node-pair seal ties (seal_ties.py), on top of patch 01. Edits in place."""
import sys

path = sys.argv[1]
s = open(path).read()


def sub(old, new):
    global s
    assert s.count(old) == 1, ("not found once", old[:90])
    s = s.replace(old, new)


sub('''    SEAL_STRIP_COLLIDES = False
''', '''    SEAL_COUPLING = "pairs"
    """How a closed seal is held (dev/seal 2026-11-07): ``pairs`` -- one breakable tie per lip node pair, break_force
    split over the point's pairs, as RoboSimStudio ties them (seal_ties.py); ``strips`` -- the earlier two rigid strips
    per point and one FixedJoint. RSS_SEAL_COUPLING overrides."""
    SEAL_STRIP_COLLIDES = False
''')

sub('''        collides = bool(int(_os.environ.get("RSS_SEAL_STRIP_COLLIDE", "1" if self.SEAL_STRIP_COLLIDES else "0") or 0))
''', '''        collides = bool(int(_os.environ.get("RSS_SEAL_STRIP_COLLIDE", "1" if self.SEAL_STRIP_COLLIDES else "0") or 0))
        coupling = (_os.environ.get("RSS_SEAL_COUPLING", self.SEAL_COUPLING) or self.SEAL_COUPLING).strip().lower()
        if coupling == "pairs":
            self._seal_pair_ties(m, scope, bag, local_of, tops, bots, rot, closed)
            return
''')

sub('''    def _stick(self, m, scope: str, sheet: str, local_of: dict) -> None:''', '''    def _seal_pair_ties(self, m, scope: str, bag: str, local_of: dict, tops, bots, rot, closed: bool) -> None:
        """A seal as RoboSimStudio holds it: per lip node pair a tie (seal_ties.build_pair_ties)."""
        from pxr import UsdPhysics

        from .seal_ties import TIE_MASS_KG, build_pair_ties

        spec = m.spec
        points = list(m.points)
        vt = [[local_of[int(g)] for g in p.a_nodes] for p in points]
        vb = [[local_of[int(g)] for g in p.b_nodes] for p in points]
        joints, point_params, attachments, first, n_bodies = build_pair_ties(
            self.stage, scope, bag, tops, bots, vt, vb, rot, closed, spec.break_force)
        # the bag never collides with its own ties (they have no collider; kept for a strips/ties mix)
        UsdPhysics.FilteredPairsAPI.Apply(self.stage.GetPrimAtPath(bag))
        self.counts["seal_tie_bodies"] += n_bodies
        self.counts["mechanism_attachments"] += len(attachments)
        self.counts["mechanism_joints"] += len(joints)
        extra = {
            "bag": bag,
            "coupling": "pairs",
            "points": point_params,
            "attachments": attachments,
            "tie": {"mass_kg": TIE_MASS_KG, "collides": False},
            "zip_in_s": self.SEAL_ZIP_IN_S,
        }
        descriptor = spec.descriptor(
            bodies=first,
            joints={spec.joined_state: joints, spec.free_state: []},
            rel_pose=None,
            extra_params=extra,
        )
        descriptor["params"]["rel_pose"] = point_params[0]["rel_pose"]
        self.stage.GetPrimAtPath(scope).SetCustomDataByKey("rss:mechanism", json.dumps(descriptor))
        self.mechanism_descriptors.append(descriptor)
        self.counts["mechanisms"] += 1
        npairs = sum(p["nodes"] for p in point_params)
        self.notes.append(
            f"seal {spec.name!r}: tied as RoboSimStudio ties it, lip node to lip node: {npairs} pairs over "
            f"{len(points)} points, each pair two {TIE_MASS_KG * 1e3:g} g tie bodies (no collider) on its nodes and a "
            f"FixedJoint breaking at break_force / pairs ({point_params[0]['pair_break_force_n']} N; a point pulled "
            f"evenly opens at {spec.break_force} N)")

    def _stick(self, m, scope: str, sheet: str, local_of: dict) -> None:''')

open(path, "w").write(s)
print("patched", path)

"""apply_patch03.py <usd_export.py>: RSS_SEAL_COUPLING=hub (seal_ties.build_hub_ties), on top of patch 02."""
import sys

path = sys.argv[1]
s = open(path).read()


def sub(old, new):
    global s
    assert s.count(old) == 1, ("not found once", old[:90])
    s = s.replace(old, new)


sub('''        if coupling == "pairs":
            self._seal_pair_ties(m, scope, bag, local_of, tops, bots, rot, closed)
            return
''', '''        if coupling in ("pairs", "hub"):
            self._seal_pair_ties(m, scope, bag, local_of, tops, bots, rot, closed, coupling)
            return
''')
sub('''    def _seal_pair_ties(self, m, scope: str, bag: str, local_of: dict, tops, bots, rot, closed: bool) -> None:
        """A seal as RoboSimStudio holds it: per lip node pair a tie (seal_ties.build_pair_ties)."""''',
    '''    def _seal_pair_ties(self, m, scope: str, bag: str, local_of: dict, tops, bots, rot, closed: bool,
                        coupling: str = "pairs") -> None:
        """A seal as RoboSimStudio holds it, node pair by node pair: ``pairs`` (seal_ties.build_pair_ties, a breakable
        tie per pair at break_force / pairs) or ``hub`` (seal_ties.build_hub_ties: hold-N/m springs from each node to
        a hub per lip, the two hubs one joint breaking at break_force -- the pairs' pull summed)."""''')
sub('''        from .seal_ties import TIE_MASS_KG, build_pair_ties
''', '''        from .seal_ties import TIE_MASS_KG, build_hub_ties, build_pair_ties
''')
sub('''        joints, point_params, attachments, first, n_bodies = build_pair_ties(
            self.stage, scope, bag, tops, bots, vt, vb, rot, closed, spec.break_force)''',
    '''        if coupling == "hub":
            joints, point_params, attachments, first, n_bodies = build_hub_ties(
                self.stage, scope, bag, tops, bots, vt, vb, rot, closed, spec.break_force,
                hold_n_per_m=float(getattr(spec, "hold", None) or 500.0))
        else:
            joints, point_params, attachments, first, n_bodies = build_pair_ties(
                self.stage, scope, bag, tops, bots, vt, vb, rot, closed, spec.break_force)''')
sub('''            "coupling": "pairs",''', '''            "coupling": coupling,''')
sub('''        self.counts["mechanism_joints"] += len(joints)''', '''        self.counts["mechanism_joints"] += len(joints)
        self.counts[f"seal_coupling_{coupling}"] += 1''')
sub('''        npairs = sum(p["nodes"] for p in point_params)
        self.notes.append(''', '''        npairs = sum(p["nodes"] for p in point_params)
        if coupling == "hub":
            self.notes.append(
                f"seal {spec.name!r}: tied as RoboSimStudio ties it: {npairs} lip node pairs over {len(points)} points, "
                f"each node a {TIE_MASS_KG * 1e3:g} g tie body (no collider) drawn by a "
                f"{point_params[0]['link_stiffness_n_per_m']:g} N/m spring to its lip's hub; the two hubs of a point one "
                f"FixedJoint breaking at {spec.break_force} N (the pairs' pull summed)")
            return
        self.notes.append(''')
open(path, "w").write(s)
print("patched", path)

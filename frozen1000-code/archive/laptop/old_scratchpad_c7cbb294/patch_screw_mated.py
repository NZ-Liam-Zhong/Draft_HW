import sys
p = sys.argv[1] + "/specs/mechanism.py"; s = open(p).read()
old = '''        if self.mated is not None:
            if self.type not in ("join", "snap", "plug") or len(self.mated) != 7:
                raise ValueError(
                    f"mechanism {self.name!r}: mated is (x, y, z, qx, qy, qz, qw), for a join, snap or plug"
                )'''
new = '''        if self.mated is not None:
            if self.type not in ("join", "snap", "plug", "screw") or len(self.mated) != 7:
                raise ValueError(
                    f"mechanism {self.name!r}: mated is (x, y, z, qx, qy, qz, qw), for a join, snap, plug or screw"
                )
            if self.type == "screw" and self.initial_state != "loose":
                raise ValueError(
                    f"screw {self.name!r}: mated is the seat of a screw built apart from its hole, so state='loose'; "
                    "a screw built seated or threaded is built at its seat and takes no mated"
                )'''
assert s.count(old) == 1; s = s.replace(old, new, 1)
old2 = '''    thread_friction: float | None = None,
    travel: float = 0.0,
) -> MechanismSpec:
    """A screw, bolt or screw cap ``part`` in a threaded hole of ``into``: seated, threaded or loose.

    Build it where it stands seated (or, ``state="threaded"``, ``travel``
    out of its seat): that pose is the seated one.'''
new2 = '''    thread_friction: float | None = None,
    travel: float = 0.0,
    mated: tuple[float, ...] | None = None,
) -> MechanismSpec:
    """A screw, bolt or screw cap ``part`` in a threaded hole of ``into``: seated, threaded or loose.

    Build it where it stands seated (or, ``state="threaded"``, ``travel``
    out of its seat): that pose is the seated one. A screw built apart from its hole (on the table, in a tray)
    is ``state="loose"`` with ``mated`` = its seated pose in ``into``'s frame ``(x, y, z, qx, qy, qz, qw)``;
    it engages when brought onto the hole's axis at the thread entry and turned in.'''
assert s.count(old2) == 1; s = s.replace(old2, new2, 1)
old3 = '''        thread_friction=thread_friction,
        travel=float(travel),
    )'''
assert s.count(old3) == 1; s = s.replace(old3, old3[:-6] + '''
        mated=None if mated is None else tuple(float(v) for v in mated),
    )''', 1)
open(p, "w").write(s); print("patched", p)

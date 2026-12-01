import sys
p = sys.argv[1]; s = open(p).read()
def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old)); s = s.replace(old, new)
rep("""        self._dynamic_now = {}
        self._dynamic_out = {}
""", """        self._dynamic_now = {}
        self._dynamic_out = {}
        self._dynamic_rest = {}
""")
rep("""            self._dynamic_out[b] = outside
""", """            self._dynamic_out[b] = outside
            self._dynamic_rest[b] = np.concatenate([-float(mass[b]) * gravity, np.zeros(3)])
""")
rep("""                    outside = self._dynamic_out.get(mirror.body)
                    if outside is not None and not teleport:
                        mirror.actor.set_external_forces_on_dofs([0, 1, 2, 3, 4, 5], [float(v) for v in outside])
                    else:
                        outside = np.zeros(6)
                        mirror.actor.clear_external_forces()
""", """                    outside = self._dynamic_out.get(mirror.body)
                    if teleport or outside is None:
                        # A placement (the scene's start, a reset): the rigid solver has not yet reported what holds the
                        # body where it was put, and with no outside force the engine's body would free-fall the tick
                        # under whatever lies on it, then be put back up through it the next (GX011526's 4 g pad:
                        # dropped 2 mm with its release liner and set back 1.1 mm into it -- the liner thrown 11 mm
                        # before its stick bonds were made, 40-75 per cent of them never made). It is taken to rest
                        # where it was placed: held against its weight, the deformables' push still answered by its
                        # inertia and handed back (:meth:`_dynamic_handback` takes the same outside force off).
                        outside = self._dynamic_rest[mirror.body]
                    mirror.actor.set_external_forces_on_dofs([0, 1, 2, 3, 4, 5], [float(v) for v in outside])
""")
open(p, 'w').write(s)

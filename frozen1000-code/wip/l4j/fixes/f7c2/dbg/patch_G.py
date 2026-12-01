import sys
p = sys.argv[1]; s = open(p).read()
def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old)); s = s.replace(old, new)
rep("""            pulled = self._pins_handed.get(b)
            if pulled is not None:
                outside += pulled
            self._dynamic_out[b] = outside
            self._dynamic_rest[b] = np.concatenate([-float(mass[b]) * gravity, np.zeros(3)])
""", """            self._dynamic_rest[b] = outside.copy()
            pulled = self._pins_handed.get(b)
            if pulled is not None:
                outside += pulled
            self._dynamic_out[b] = outside
""")
rep("""                    if teleport or outside is None:
                        # A placement (the scene's start, a reset): the rigid solver has not yet reported what holds the
                        # body where it was put, and with no outside force the engine's body would free-fall the tick
                        # under whatever lies on it, then be put back up through it the next (GX011526's 4 g pad:
                        # dropped 2 mm with its release liner and set back 1.1 mm into it -- the liner thrown 11 mm
                        # before its stick bonds were made, 40-75 per cent of them never made). It is taken to rest
                        # where it was placed: held against its weight, the deformables' push still answered by its
                        # inertia and handed back (:meth:`_dynamic_handback` takes the same outside force off).
                        outside = self._dynamic_rest[mirror.body]
""", """                    if teleport or outside is None:
                        # A placement (the scene's start, a reset): the rigid solver's contacts are its step from the
                        # placed state, and they are what holds the body there; the pins' pulls handed at the last
                        # tick belong to the state before it. Given nothing, the engine's body free-fell the tick
                        # under whatever lay on it and was put back up through it the next (GX011526's 4 g pad on the
                        # table: dropped 2 mm with its release liner, then set 1.1 mm back into it -- the liner thrown
                        # 11 mm before its stick bonds were made, 40-75 per cent of them never made).
                        outside = self._dynamic_rest[mirror.body]
""")
rep("""        self._dynamic_rest = {}
""", """        self._dynamic_rest = {}  # the rigid contacts alone: what a placement tick starts from
""")
open(p, 'w').write(s)

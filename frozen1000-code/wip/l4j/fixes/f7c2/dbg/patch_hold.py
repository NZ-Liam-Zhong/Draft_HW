import sys
p = sys.argv[1]; s = open(p).read()
def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:60], s.count(old)); s = s.replace(old, new)
rep("""        if dynamic:
            self._dynamic_tick(dynamic, state, targets, dt)
""", """        if dynamic:
            self._hold_placed(targets, teleport)
            self._dynamic_tick(dynamic, state, targets, dt)
""")
rep("""                if mirror.dynamic:
                    # What the deformables did""", """                if mirror.dynamic and mirror.body in self._held:
                    self._dynamic_handed[mirror.body] = (np.zeros(3), np.zeros(3))  # a placement is not motion
                    continue
                if mirror.dynamic:
                    # What the deformables did""")
rep("""    def _place(self, actor: Any, pose: np.ndarray) -> None:""", '''    def _hold_placed(self, targets: dict[int, np.ndarray], teleport: bool) -> None:
        """A teleport tick (the scene's start, a reset) places a dynamic mirror's body at rest, and the rigid solver has
        not yet reported what holds it there: given no outside force, the engine's body free-falls the whole tick under
        whatever lies on it, and the next tick puts it back up through it (GX011526's 4 g pad: dropped 2 mm with its
        release liner, then set back 1.1 mm into it -- the liner thrown 11 mm before its stick bonds were made, 40-75 per
        cent of them never made). For that tick its static stand-in answers the deformables instead, placed at the body,
        at rest, as every placed shape is, and nothing is handed back across the placement. The next tick the dynamic
        mirror takes over, with the rigid solver's contacts on the body as its outside force (:meth:`_dynamic_tick`)."""
        self._held &= {m.body for m in self.mirrors if m.dynamic}
        if not (teleport or self._held):
            return
        for mirror in self.mirrors:
            if not (mirror.dynamic and mirror.twin is not None):
                continue
            if teleport:
                self._place(mirror.twin, compose(np.asarray(targets[mirror.body], dtype=np.float64), mirror.local))
                if mirror.body not in self._held:
                    self._contacts_of(mirror.actor, mirror.world, False)
                    self._contacts_of(mirror.twin, mirror.world, True)
                    self._held.add(mirror.body)
            elif mirror.body in self._held:
                self._contacts_of(mirror.twin, mirror.world, False)
                self._contacts_of(mirror.actor, mirror.world, True)
                self._held.discard(mirror.body)

    def _place(self, actor: Any, pose: np.ndarray) -> None:''')
rep("""        self._dynamic_handed: dict[int, tuple[np.ndarray, np.ndarray]] = {}
""", """        self._dynamic_handed: dict[int, tuple[np.ndarray, np.ndarray]] = {}
        self._held: set[int] = set()
        \"\"\"Dynamic mirror bodies whose static stand-in answers the deformables this tick (:meth:`_hold_placed`).\"\"\"
""")
open(p, 'w').write(s)

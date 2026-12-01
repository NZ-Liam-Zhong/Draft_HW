import sys
p = sys.argv[1]; s = open(p).read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:60], s.count(a)); s = s.replace(a, b)
# 1. handle cache refresh after the stand-in swap
rep("""            log.info("superdex: body %d is ridden by pins; its mirror is kinematic", mirror.body)
        self.mirrors = mirrors
""", """            log.info("superdex: body %d is ridden by pins; its mirror is kinematic", mirror.body)
        self.mirrors = mirrors
        self._mirror_bodies = None  # the stand-in's handle now names the body (contact_points' against=)
""")
# 2. feedback loop: ridden stand-ins' soft contact goes to the implicit solve
rep("""                    self._dynamic_handback(mirror, targets, dt)
                    continue
                on_soft = np.zeros(3)""", """                    self._dynamic_handback(mirror, targets, dt)
                    continue
                if mirror.parked is not None and self._fed and _implicit_ridden_contact():
                    # A ridden body's stand-in: its soft contacts are internal to the same pair its pins bond (a label
                    # glued to a strip presses it where the bonds pull it), so they are handed back in the pins' solve
                    # (:meth:`_implicit_pulls`), at the same state and implicitly, not a ramped step late.
                    samples = self._ridden_samples(mirror)
                    if samples is not None:
                        ridden_soft[mirror.body] = samples
                        continue
                on_soft = np.zeros(3)""")
rep("""            self._acc.begin()
            handed_pins: dict[int, np.ndarray] = {}
""", """            self._acc.begin()
            handed_pins: dict[int, np.ndarray] = {}
            ridden_soft: dict[int, dict[str, np.ndarray]] = {}
""")
rep("""                for pin, pulls in self._implicit_pulls(self.pin_reactions(), poses, state, dt).items():""",
"""                self._soft_handed = {}
                for pin, pulls in self._implicit_pulls(self.pin_reactions(), poses, state, dt, ridden_soft).items():""")
rep("""            self._pins_handed = handed_pins
""", """            self._pins_handed = handed_pins
            for body, (force, torque, com) in self._soft_handed.items():
                self._acc.add(body, force, com, poses[body], torque=torque, direct=True)
""")
# 3. solver: optional impulses out
rep("""    def _solve_contacted(a: np.ndarray, b: np.ndarray, jac: np.ndarray, floor: np.ndarray, mus: np.ndarray) -> np.ndarray:""",
"""    def _solve_contacted(
        a: np.ndarray, b: np.ndarray, jac: np.ndarray, floor: np.ndarray, mus: np.ndarray, impulses: bool = False
    ) -> np.ndarray | tuple[np.ndarray, np.ndarray]:""")
rep("""            if delta < 1.0e-12:
                break
        return v0 + a_inv @ (jac.T @ lam)""", """            if delta < 1.0e-12:
                break
        v1 = v0 + a_inv @ (jac.T @ lam)
        return (v1, lam) if impulses else v1""")
# 4. implicit_pulls signature + soft rows
rep("""    def _implicit_pulls(
        self, reactions: dict[int, np.ndarray], poses: dict[int, np.ndarray], state: Any, dt: float
    ) -> dict[int, np.ndarray]:""", """    def _implicit_pulls(
        self,
        reactions: dict[int, np.ndarray],
        poses: dict[int, np.ndarray],
        state: Any,
        dt: float,
        soft: dict[int, dict[str, np.ndarray]] | None = None,
    ) -> dict[int, np.ndarray]:""")
rep("""        A body with no mass (static, kinematic) is handed its pulls as they are.
        \"\"\"""", """        A body with no mass (static, kinematic) is handed its pulls as they are.

        ``soft`` (:meth:`_ridden_samples`) are the deformables' contact samples on a ridden body's stand-in, SuperDex's
        own per-sample force at the same state as the pulls. They enter like the bonds: their force in ``F``, and their
        stiffness -- the engine's contact, far stiffer than a bond -- as what it is in the limit, a constraint: the
        body may not close on a sample faster than its gap allows (the sample's own normal velocity less
        ``gap / dt``). Their hand-back is the reported force plus the constraint's impulse over the step, stored in
        ``self._soft_handed`` ``{body: (force, torque, com)}``. A label glued to a 2 g strip presses it where its bonds
        pull it; handed back a ramped step late, the press fought the implicit pulls (bond pull 64-512x the strip's
        weight, never at rest).
        \"\"\"""")
rep("""        if not reactions or dt <= 0.0:
            return reactions""", """        if not hasattr(self, "_soft_handed"):
            self._soft_handed = {}
        if not reactions or dt <= 0.0:
            return reactions""")
rep("""            touching = contacts.get(body) if contacts else None
            if touching:
                jac, floor, mus = [], [], []""", """            touching = contacts.get(body) if contacts else None
            pressed = soft.get(body) if soft else None
            n_rigid = 0
            if pressed is not None and len(pressed["pos"]):
                arms_c = pressed["pos"] - com
                f_soft = pressed["force"].sum(axis=0)
                t_soft = np.cross(arms_c, pressed["force"]).sum(axis=0)
                force[:3] += f_soft
                force[3:] += t_soft
            if touching or (pressed is not None and len(pressed["pos"])):
                jac, floor, mus = [], [], []""")
rep("""                    floor.append(far - max(gap, 0.0) / dt)
                    mus.append(mu)
                v1 = self._solve_contacted(
                    big_m + dt * dt * stiff, big_m @ v + dt * (rest + force), np.asarray(jac), np.asarray(floor), np.asarray(mus)
                )""", """                    floor.append(far - max(gap, 0.0) / dt)
                    mus.append(mu)
                n_rigid = len(floor)
                if pressed is not None:
                    for arm, normal, vs, gap in zip(arms_c, pressed["normal"], pressed["v_soft"], pressed["gap"], strict=True):
                        t1 = np.cross(normal, [1.0, 0.0, 0.0] if abs(normal[0]) < 0.9 else [0.0, 1.0, 0.0])
                        t1 /= np.linalg.norm(t1)
                        t2 = np.cross(normal, t1)
                        for d in (normal, t1, t2):
                            jac.append(np.concatenate([d, np.cross(arm, d)]))
                        # frictionless rows: the sample's friction is in its reported force already
                        floor.append(float(normal @ vs) - max(float(gap), 0.0) / dt)
                        mus.append(0.0)
                v1, lam = self._solve_contacted(
                    big_m + dt * dt * stiff,
                    big_m @ v + dt * (rest + force),
                    np.asarray(jac),
                    np.asarray(floor),
                    np.asarray(mus),
                    impulses=True,
                )
                if pressed is not None and len(pressed["pos"]):
                    extra = np.asarray(jac)[3 * n_rigid :].T @ lam[3 * n_rigid :] / dt
                    self._soft_handed[body] = (f_soft + extra[:3], t_soft + extra[3:], com)""")
# 5. helper + switch
rep("""    def _dynamic_handback(self, mirror: Any, targets: dict[int, np.ndarray], dt: float) -> None:""",
"""    def _ridden_samples(self, mirror: Any) -> dict[str, np.ndarray] | None:
        \"\"\"The deformables' contact samples on a ridden body's stand-in, in the body's frame of action: ``pos``,
        ``normal`` (into the body), ``force`` (on the body), ``v_soft`` (the sample's velocity), ``gap``. ``None`` when
        a deformable in reach cannot report samples (its aggregate force then takes the explicit path).\"\"\"
        mine = _handle_value(mirror.actor)
        cols: dict[str, list] = {"pos": [], "normal": [], "force": [], "v_soft": [], "gap": []}
        for entry in self.actors_by_world.get(mirror.world, ()):
            read = entry.get("contacts")
            if read is None:
                if np.any(np.asarray(entry["actor"].get_contact_force_from_actor_world(mirror.actor), dtype=np.float64)):
                    return None
                continue
            soft = _handle_value(entry["actor"])
            for point in read():
                a, b = point.actor_a.value, point.actor_b.value
                if {a, b} != {soft, mine}:
                    continue
                normal = np.asarray(point.normal, dtype=np.float64)
                force = np.asarray(point.force, dtype=np.float64)
                if a == soft:
                    # reported with the deformable as A: normal into it, force on it
                    pos, vs = np.asarray(point.pos_a, dtype=np.float64), np.asarray(point.point_velocity_a, dtype=np.float64)
                    cols["normal"].append(-normal)
                    cols["force"].append(-force)
                else:
                    pos, vs = np.asarray(point.pos_b, dtype=np.float64), np.asarray(point.point_velocity_b, dtype=np.float64)
                    cols["normal"].append(normal)
                    cols["force"].append(force)
                cols["pos"].append(pos)
                cols["v_soft"].append(vs)
                cols["gap"].append(float(point.distance))
        if not cols["pos"]:
            return {k: np.zeros((0, 3)) if k != "gap" else np.zeros(0) for k in cols}
        return {k: np.asarray(v, dtype=np.float64) for k, v in cols.items()}

    def _dynamic_handback(self, mirror: Any, targets: dict[int, np.ndarray], dt: float) -> None:""")
rep("""def _no_contacts(n: int = 0) -> dict[str, np.ndarray]:""", """def _implicit_ridden_contact() -> bool:
    \"\"\"Kill switch ``ROBOSIMSTUDIO_RIDDEN_CONTACT=explicit``: a ridden stand-in's soft contact back on the ramped path.\"\"\"
    return os.environ.get("ROBOSIMSTUDIO_RIDDEN_CONTACT", "implicit").strip().lower() != "explicit"


def _no_contacts(n: int = 0) -> dict[str, np.ndarray]:""")
open(p, "w").write(s)
print("ok")

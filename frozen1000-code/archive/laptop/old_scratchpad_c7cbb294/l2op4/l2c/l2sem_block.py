# ------------------------------------------------------------------ Level 2 semantics for moved checks (L2g 2026-11-14)
# Keys doab_eval does not read in a moved check (task["level2_checks_*"]) used to be reported unscored. These are now
# MODELLED here, measured every physics step (or every L2SEM_TICK_S for pose measures) over the whole run:
#   observer   the twin's own evaluation.py DeviceObserver, fed joint positions every step. Its events
#              (support_seated, timer_started, opened ...) and history modes (maximum_since_reset,
#              maximum_after_timer_setting, current_after_events, support_joint/support_upper) are twin-defined,
#              so the twin's code is the definition. Entry i of a level2_checks_* list = measurements()[i] and
#              checks()[i] (both must hold; "in their written order").
#   maxhist    history maximum_since_reset alone: the running maximum of the base measure since the episode start.
#   mechcount  mechanism_state + min_breaks / min_snaps: break = the manifest's break.from_state -> to_state,
#              snap = a trigger's from_state -> to_state, counted at every physics step (robosimstudio m.breaks/snaps).
#   timescope  time_scope any_past_interval (held hold_s at some time = latched), any_past_interval_after_open
#              (latched counting only samples after every any_past_interval check of the list latched = "open"),
#              terminal (the final hold_s window); require_open_then_place: terminal samples count only once open and
#              place (the after_open checks) latched -- the TaskProgress semantics of EM1-0796's twin.
# Anything else (after, unknown history modes, require_event without a twin observer) stays pass None + unscored_keys.
L2SEM_TICK_S = 0.05
L2SEM_TIME_SCOPES = ("any_past_interval", "any_past_interval_after_open", "terminal")
L2SEM_OBSERVER_KEYS = {"require_event", "require_events", "support_joint", "support_upper", "history:maximum_since_reset",
                       "history:maximum_after_timer_setting", "history:current_after_events"}


def _l2sem_observer_cls(twin):
    p = Path(twin) / "evaluation.py" if twin else None
    if not p or not p.exists() or "class DeviceObserver" not in p.read_text():
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location("_l2sem_twin_evaluation", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.DeviceObserver


class L2Sem:
    def __init__(self, rows, scene, de, twin, dt):
        self.scene, self.de, self.dt = scene, de, dt
        self.tick = max(1, round(L2SEM_TICK_S / dt))
        self.rows = [r for r in rows if r["unscored"]]
        self.obs, self.obs_err, self.obs_joints = None, None, []
        bykey = {}
        for r in rows:
            bykey.setdefault(r["key"], []).append(r)
        self.bykey = bykey
        for rs in bykey.values():
            for i, r in enumerate(rs):
                r["idx"] = i
        Obs, n_meas = None, None
        try:
            Obs = _l2sem_observer_cls(twin)
            if Obs is not None:
                n_meas = len(Obs().measurements())
        except Exception as exc:  # noqa: BLE001
            self.obs_err = f"twin DeviceObserver did not load: {type(exc).__name__}: {exc}"
            Obs = None
        for r in self.rows:
            u, c = set(r["unscored"]), r["check"]
            ar, m = c.get("args") or {}, c.get("measure")
            r["mode"], r["samples"] = None, []
            if Obs is not None and u <= (L2SEM_OBSERVER_KEYS | {"history:maximum_since_reset"}) \
                    and len(bykey[r["key"]]) == n_meas and m == "joint_position":
                r["mode"] = "observer"
                for jk in ("joint", "support_joint"):
                    if ar.get(jk):
                        self.obs_joints.append((ar["a"], ar[jk]))
            elif u == {"history:maximum_since_reset"}:
                r["mode"], r["base"], r["run_max"] = "maxhist", {**c, "args": {k: v for k, v in ar.items() if k != "history"}}, None
            elif m == "mechanism_state" and u <= {"min_breaks", "min_snaps"}:
                d = scene.mech.get(ar.get("a")) or {}
                brk = d.get("break") or {}
                snaps = [(t.get("from_state"), t.get("to_state")) for t in (d.get("triggers") or {}).values()
                         if t.get("from_state") and t.get("to_state")]
                if brk.get("from_state") and brk.get("to_state") and snaps:
                    r.update(mode="mechcount", brk=(brk["from_state"], brk["to_state"]), snaps=snaps, prev=None,
                             nb=0, ns=0, base={**c, "args": {k: v for k, v in ar.items() if k not in ("min_breaks", "min_snaps")}})
                else:
                    r["why"] = f"mechanism {ar.get('a')!r}: manifest has no break + snap transition to count"
            elif u <= {"time_scope", "require_open_then_place"} and ar.get("time_scope") in L2SEM_TIME_SCOPES:
                r.update(mode="timescope", scope=ar["time_scope"], rotp=bool(ar.get("require_open_then_place")),
                         base={**c, "args": {k: v for k, v in ar.items() if k not in ("time_scope", "require_open_then_place")}})
            elif u & L2SEM_OBSERVER_KEYS and Obs is None:
                r["why"] = self.obs_err or "event / history keys are twin-defined and the twin has no evaluation.py DeviceObserver"
            elif Obs is not None and len(bykey[r["key"]]) != n_meas:
                r["why"] = f"twin DeviceObserver has {n_meas} measurements, {r['key']} has {len(bykey[r['key']])} entries"
        if any(r["mode"] == "observer" for r in self.rows):
            self.obs = Obs()
            self.obs_joints = sorted(set(self.obs_joints))
        self.scored = [r for r in self.rows if r["mode"]]

    # every physics step
    def on_step(self, t, n):
        sc = self.scene
        if self.obs is not None:
            try:
                js = {j: float(sc.joint_position(a, j)[0]) for a, j in self.obs_joints}
                self.obs.update(self.dt, js)
                meas = list(self.obs.measurements())
                for r in self.rows:
                    if r["mode"] == "observer":
                        v = float(meas[r["idx"]])
                        r["samples"].append((t, v, self.de.compare(v, r["check"].get("op"), r["check"].get("value"))))
            except Exception as exc:  # noqa: BLE001
                self.obs_err = f"DeviceObserver.update failed: {type(exc).__name__}: {exc}"
                self.obs = None
                for r in self.rows:
                    if r["mode"] == "observer":
                        r["mode"], r["why"] = None, self.obs_err
        for r in self.rows:
            if r["mode"] == "mechcount":
                st = sc.measure(r["base"]).get("value")
                if r["prev"] is not None and st is not None and st != r["prev"]:
                    if (r["prev"], st) == r["brk"]:
                        r["nb"] += 1
                    if (r["prev"], st) in r["snaps"]:
                        r["ns"] += 1
                if st is not None:
                    r["prev"] = st
                ar = r["check"].get("args") or {}
                ok = None if st is None else (self.de.compare(st, r["check"].get("op"), r["check"].get("value"))
                                              and r["nb"] >= int(ar.get("min_breaks", 0)) and r["ns"] >= int(ar.get("min_snaps", 0)))
                r["samples"].append((t, st, ok))
        if n % self.tick:
            return
        for r in self.rows:
            if r["mode"] == "maxhist":
                v = sc.measure(r["base"]).get("value")
                if isinstance(v, (int, float)):
                    r["run_max"] = v if r["run_max"] is None else max(r["run_max"], v)
                v = r["run_max"]
                r["samples"].append((t, v, self.de.compare(v, r["check"].get("op"), r["check"].get("value"))))
            elif r["mode"] == "timescope":
                m = sc.measure(r["base"])
                r["samples"].append((t, m.get("value"), m.get("pass")))

    @staticmethod
    def _latch(samples, h, t_from=None):
        """time the check first held continuously for h (samples at/after t_from), else None"""
        run = None
        for t, _, ok in samples:
            if t_from is not None and t < t_from - 1e-9:
                continue
            if ok:
                run = t if run is None else run
                if t - run >= h - 1e-9:
                    return t
            else:
                run = None
        return None

    @staticmethod
    def _window(samples, h, t_from=None):
        if not samples:
            return None, None, {"unmeasurable": "no samples"}
        te = samples[-1][0]
        win = [s for s in samples if s[0] >= te - h - 1e-9]
        det = {"window_s": [round(win[0][0], 3), round(te, 3)], "n_samples": len(win)}
        if t_from is not None and win[0][0] < t_from - 1e-9:
            return False, win[-1][1], {**det, "not_eligible_until": round(t_from, 3)}
        oks = [s[2] for s in win]
        ok = None if any(o is None for o in oks) else all(oks)
        bad = next((s for s in win if s[2] is False), None)
        return ok, (bad or win[-1])[1], det

    def verdicts(self):
        out = {}
        lat = {}
        for r in self.scored:   # latches first (open / place)
            if r["mode"] == "timescope" and r["scope"] == "any_past_interval":
                lat[id(r)] = self._latch(r["samples"], float(r["check"].get("hold_s") or 0.0))
        for k, rs in self.bykey.items():
            opens = [r for r in rs if r.get("mode") == "timescope" and r["scope"] == "any_past_interval"]
            t_open = None if not opens or any(lat[id(r)] is None for r in opens) else max(lat[id(r)] for r in opens)
            for r in rs:
                if r.get("mode") == "timescope" and r["scope"] == "any_past_interval_after_open":
                    lat[id(r)] = None if t_open is None else self._latch(r["samples"], float(r["check"].get("hold_s") or 0.0), t_open)
            places = [r for r in rs if r.get("mode") == "timescope" and r["scope"] == "any_past_interval_after_open"]
            t_place = None if t_open is None or not places or any(lat[id(r)] is None for r in places) \
                else max(lat[id(r)] for r in places)
            for r in rs:
                if r not in self.scored:
                    continue
                c, h = r["check"], float(r["check"].get("hold_s") or 0.0)
                det = {"semantics": r["mode"], "keys_scored": r["unscored"]}
                if r["mode"] == "timescope" and r["scope"] != "terminal":
                    tl = lat[id(r)]
                    best = [s[1] for s in r["samples"] if isinstance(s[1], (int, float))]
                    if not r["samples"] or all(s[2] is None for s in r["samples"]):
                        ok, val = None, None
                        det["unmeasurable"] = "no measurable sample"
                    else:
                        ok = tl is not None
                        val = r["samples"][-1][1] if not best else (max(best) if c.get("op") in (">=", ">") else min(best))
                    det.update(time_scope=r["scope"], latched_t=None if tl is None else round(tl, 3),
                               open_t=None if t_open is None else round(t_open, 3))
                    if r["scope"] == "any_past_interval_after_open" and t_open is None:
                        det["not_eligible"] = "never opened (an any_past_interval check of this list did not latch)"
                elif r["mode"] == "timescope":
                    t_el = None
                    if r["rotp"]:
                        if not opens or not places:
                            out[id(r)] = (None, None, {**det, "unmeasurable": "require_open_then_place without open / place checks in " + k})
                            continue
                        t_el = None if t_place is None else max(t_open, t_place)
                        det.update(open_t=None if t_open is None else round(t_open, 3),
                                   place_t=None if t_place is None else round(t_place, 3))
                        if t_el is None:
                            out[id(r)] = (False, r["samples"][-1][1] if r["samples"] else None,
                                          {**det, "not_eligible": "open then place never happened"})
                            continue
                    ok, val, d2 = self._window(r["samples"], h, t_el)
                    det.update(d2)
                else:
                    ok, val, d2 = self._window(r["samples"], h)
                    det.update(d2)
                    if r["mode"] == "observer":
                        ck = list(self.obs.checks().items()) if self.obs is not None else []
                        name, cv = ck[r["idx"]] if r["idx"] < len(ck) else (None, None)
                        det["observer_check"] = {name: cv}
                        if ok is True and cv is not True:
                            ok = False if cv is False else None
                        det["observer_counts"] = {k2: getattr(self.obs, k2) for k2 in
                                                  ("setting_presses", "start_presses", "opened", "propped", "ever_started")
                                                  if hasattr(self.obs, k2)}
                    if r["mode"] == "mechcount":
                        det.update(breaks=r["nb"], snaps=r["ns"])
                if isinstance(val, float):
                    val = round(val, 6)
                out[id(r)] = (ok, val, det)
        return out



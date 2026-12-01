# hold_dbg.py SCRIPT ARGS...: run a rig with _hold_placed variants. HV=noop|toggle (default: as staged)
import os, sys, runpy
import robosimstudio.engines.superdex.bridge as BR
HV = os.environ.get("HV", "")
_orig = BR.SuperdexBridge._hold_placed
def hp(self, targets, teleport):
    if HV == "noop":
        return
    if HV == "toggle":  # dynamic actor off on teleport, back on next tick, no twin
        for m in self.mirrors:
            if not m.dynamic: continue
            if teleport and m.body not in self._held:
                self._contacts_of(m.actor, m.world, False); self._held.add(m.body); print("HOLDDBG off", m.body, flush=True)
            elif not teleport and m.body in self._held:
                self._contacts_of(m.actor, m.world, True); self._held.discard(m.body); print("HOLDDBG on", m.body, flush=True)
        return
    if HV == "ononly":
        if teleport:
            for m in self.mirrors:
                if m.dynamic: self._contacts_of(m.actor, m.world, True); print("HOLDDBG on-only", m.body, flush=True)
        return
    if HV == "late":
        self._n = getattr(self, "_n", 0) + 1
        G = int(os.environ.get("GAP", "1"))
        m0 = [m for m in self.mirrors if m.dynamic][:1]
        if m0 and 17 <= self._n <= 26 + G:
            import numpy as np
            f = sum(np.asarray(e["actor"].get_contact_force_from_actor_world(m0[0].actor), float) for e in self.actors_by_world.get(m0[0].world, ()))
            print("HOLDDBG f", self._n, np.round(f, 5).tolist(), "z", round(float(list(m0[0].actor.get_root_transform().translation)[2]), 5), flush=True)
        for m in self.mirrors:
            if m.dynamic and self._n in (20, 20 + G): self._contacts_of(m.actor, m.world, self._n == 20 + G); print("HOLDDBG late", self._n, m.body, flush=True)
        return
    before = set(self._held); _orig(self, targets, teleport)
    if before != self._held: print("HOLDDBG held", sorted(before), "->", sorted(self._held), "teleport", teleport, flush=True)
BR.SuperdexBridge._hold_placed = hp
sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name="__main__")

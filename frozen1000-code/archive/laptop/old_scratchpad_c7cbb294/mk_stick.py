import shutil, subprocess
from pathlib import Path
SRC = Path.home() / "rss/rss_real2sim_pipeline/rss_isaac_export"
DST = Path.home() / "rss/fixes/_exporter/stick_pkg/rss_isaac_export"
shutil.rmtree(DST.parent, ignore_errors=True); DST.parent.mkdir(parents=True)
shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("__pycache__"))
p = DST / "usd_export.py"; s = p.read_text()
old = '''        vtx, anchors = [], []
        for pin in m.pins:
            for k in np.flatnonzero(pin.alive):
                g = int(pin.nodes[k])
                if g in local_of:
                    vtx.append(local_of[g])
                    anchors.append(np.asarray(pin.local[k], float))
        stuck = spec.initial_state == spec.joined_state
'''
new = '''        vtx, anchors = [], []
        stuck = spec.initial_state == spec.joined_state
        # PROPOSAL 2026-11-12 (staged): the bundle is the scene in its INITIAL state, so a stick built stuck exports
        # its AS-BUILT bonds, not the ones still alive when the export ran. GX011526's liner peeled during the settle
        # (or the twin was saved peeled) -> 0 bonds, no attachment, while the descriptor said 'stuck'. As built:
        # a re-sticking stick's ``laid`` rows; otherwise every row (make() only pins the nodes it bonded).
        peeled_since = 0
        for pin in m.pins:
            alive = np.asarray(pin.alive, bool)
            if stuck:
                laid = getattr(pin, "laid", None)
                built = np.asarray(laid, bool) if laid is not None else np.ones(len(pin.nodes), bool)
                peeled_since += int((built & ~alive).sum())
                rows = np.flatnonzero(built)
            else:
                rows = np.flatnonzero(alive)
            for k in rows:
                g = int(pin.nodes[k])
                if g in local_of:
                    vtx.append(local_of[g])
                    anchors.append(np.asarray(pin.local[k], float))
        if peeled_since:
            self.notes.append(f"stick {spec.name!r}: {peeled_since} as-built bonds had let go in the sim before export; "
                              "exported as built (the initial state)")
            self.counts["stick_bonds_restored"] += peeled_since
'''
assert s.count(old) == 1, s.count(old)
p.write_text(s.replace(old, new))
r = subprocess.run(["diff", "-u", str(SRC / "usd_export.py"), str(p)], capture_output=True, text=True)
(DST.parent.parent / "stick_asbuilt_export.diff").write_text(r.stdout); print("ok")

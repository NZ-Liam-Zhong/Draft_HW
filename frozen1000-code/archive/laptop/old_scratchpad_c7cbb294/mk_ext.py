"""Staged exporter extensions (2026-11-12, fix VM, NOT deployed): ~/rss/fixes/_exporter/ext_pkg/rss_isaac_export =
production + joint-start clamp + particle sets in the manifest. One diff per extension in ~/rss/fixes/_exporter/."""
import shutil, subprocess
from pathlib import Path
H = Path.home() / "rss"; X = H / "fixes/_exporter/ext_pkg"; PROD = H / "rss_real2sim_pipeline/rss_isaac_export/usd_export.py"
shutil.rmtree(X, ignore_errors=True); X.mkdir(parents=True)
shutil.copytree(PROD.parent, X / "rss_isaac_export", ignore=shutil.ignore_patterns("__pycache__"))
p = X / "rss_isaac_export/usd_export.py"
# 1. joint-start clamp (same text as clamp_pkg)
p.write_text((H / "fixes/_exporter/clamp_pkg/rss_isaac_export/usd_export.py").read_text())
s = p.read_text()
# 2. particle sets
a = '            "notes": self.notes,'
assert s.count(a) == 1
s = s.replace(a, '            "particle_sets": self._particle_sets_manifest(),\n' + a)
helper = '''
    def _particle_sets_manifest(self) -> dict:
        """PROPOSAL 2026-11-12: every named particle set of an exported deformable (spec ``particle_sets`` selectors
        and sets an entity resolves itself, ``entity.sets`` keyed "<name>/<set>") as indices into its exported points,
        so evaluators can measure sub-parts (feature_a/a_set/particle_set... checks): {object: {set: [vertex, ...]}}."""
        out: dict = {}
        paths = getattr(self, "deformable_paths", {})
        names = []
        try:
            names = list(self.sim.names())
        except Exception:  # noqa: BLE001
            return out
        for name in names:
            got = paths.get(name)
            if got is None:
                continue
            try:
                ent = self.sim[name].entity
            except Exception:  # noqa: BLE001
                continue
            sets = dict(getattr(ent, "sets", {}) or {})
            if not sets:
                continue
            local_of = {int(g): i for i, g in enumerate(np.asarray(got[1]).reshape(-1))}
            for key, idx in sets.items():
                obj, _, set_name = str(key).rpartition("/")
                vtx = [local_of[int(g)] for g in np.asarray(idx).reshape(-1) if int(g) in local_of]
                if vtx:
                    out.setdefault(obj or name, {})[set_name] = vtx
        if out:
            self.notes.append(f"particle sets exported for {sorted(out)} (manifest particle_sets)")
        return out
'''
i = s.index("    def _held_mechanisms(self)")
s = s[:i] + helper.lstrip("\n") + "\n" + s[i:]
p.write_text(s); compile(s, str(p), "exec")
c = (H / "fixes/_exporter/clamp_pkg/rss_isaac_export/usd_export.py")
d = subprocess.run(["diff", "-u", str(c), str(p)], capture_output=True, text=True).stdout
(H / "fixes/_exporter/particle_sets_export.diff").write_text(d.replace(str(c), "a/rss_isaac_export/usd_export.py").replace(str(p), "b/rss_isaac_export/usd_export.py"))
print("ok", len(d.splitlines()))

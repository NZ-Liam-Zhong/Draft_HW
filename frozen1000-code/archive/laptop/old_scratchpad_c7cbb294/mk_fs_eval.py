import shutil, subprocess
from pathlib import Path
H = Path.home() / "rss"; X = H / "isaac_doab_fs"
shutil.rmtree(X, ignore_errors=True); shutil.copytree(H / "isaac_doab", X, ignore=shutil.ignore_patterns("__pycache__", "*.bak*"))
p = X / "doab_eval.py"; s = p.read_text()
old = '''        if feats:
            raise Unmeasurable(f"named particle sets ({', '.join(f'{k}={args[k]!r}' for k in feats)}) are the twin's own "
                               "(RSS geometry / task_metrics), not in the exported bundle")'''
new = '''        if feats:
            # PROPOSAL 2026-11-12: named sets resolved through the bundle's manifest "particle_sets" (exporter extension);
            # a set the bundle does not carry stays UNMEASURABLE (never an origin-distance false pass)
            psets = self.manifest.get("particle_sets") or {}

            def _named(obj, keys):
                for k in keys:
                    if k in args:
                        got = (psets.get(obj) or {}).get(args[k]) if isinstance(obj, str) else None
                        if got is None:
                            raise Unmeasurable(f"named particle set {k}={args[k]!r} of {obj!r} is not in the bundle's "
                                               "manifest particle_sets (twin-only geometry)")
                        return list(got)
                return None
            if m != "distance":
                raise Unmeasurable(f"named particle sets ({', '.join(f'{k}={args[k]!r}' for k in feats)}) only for distance")
            ia = _named(a, ("feature_a", "a_feature", "a_set"))
            ib = _named(b, ("feature_b", "b_feature", "b_set"))
            args = dict(args, a_points=ia, b_points=ib)
            for k in feats:
                args.pop(k, None)'''
assert s.count(old) == 1
s = s.replace(old, new); p.write_text(s); compile(s, str(p), "exec")
d = subprocess.run(["diff", "-u", str(H / "isaac_doab/doab_eval.py"), str(p)], capture_output=True, text=True).stdout
(H / "fixes/_exporter/particle_sets_eval.diff").write_text(d); print("ok", len(d.splitlines()))

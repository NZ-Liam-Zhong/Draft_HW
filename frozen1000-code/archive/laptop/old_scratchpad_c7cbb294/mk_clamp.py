import shutil, subprocess
from pathlib import Path
H = Path.home() / "rss"; X = H / "fixes/_exporter/clamp_pkg"
shutil.rmtree(X, ignore_errors=True); X.mkdir(parents=True)
shutil.copytree(H / "rss_real2sim_pipeline/rss_isaac_export", X / "rss_isaac_export", ignore=shutil.ignore_patterns("__pycache__"))
p = X / "rss_isaac_export/usd_export.py"; s = p.read_text()
old = '        prim.CreateAttribute(f"state:{token}:physics:position", Sdf.ValueTypeNames.Float).Set(float(to_usd(float(dof["q"]))))'
new = '''        q0 = float(dof["q"])
        # PROPOSAL 2026-11-12: a start coordinate past its limit (a settle pressing a part into a soft stop, e.g.
        # 3da8c7b7 box_01's lid -83.146 deg vs -83.079 deg) starts PhysX with a limit violation: clamp it into the limits
        if _finite_limit(lo) and _finite_limit(hi) and lo <= hi and not (lo <= q0 <= hi):
            self.notes.append(f"joint {path}: start {to_usd(q0):.4f} clamped into [{to_usd(lo):.4f}, {to_usd(hi):.4f}]")
            self.counts["joint_start_clamped"] += 1
            q0 = min(max(q0, lo), hi)
        prim.CreateAttribute(f"state:{token}:physics:position", Sdf.ValueTypeNames.Float).Set(float(to_usd(q0)))'''
assert s.count(old) == 1
p.write_text(s.replace(old, new))
compile(p.read_text(), str(p), "exec")
d = subprocess.run(["diff", "-u", str(H / "rss_real2sim_pipeline/rss_isaac_export/usd_export.py"), str(p)], capture_output=True, text=True).stdout
(H / "fixes/_exporter/joint_start_clamp.diff").write_text(d); print("ok", len(d.splitlines()), "diff lines")

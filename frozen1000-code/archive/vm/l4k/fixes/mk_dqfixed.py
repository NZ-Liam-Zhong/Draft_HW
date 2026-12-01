from pathlib import Path
s = Path.home().joinpath("rss/dq.py").read_text()
reps = [
    ('f"{BUCKET}/to_gcp/doability/{sid}"', 'f"{BUCKET}/fixes_staged/{sid}/as_doability"'),
    ('name = f"{sid}__doab" if a.level == "rss" else f"{sid}__{a.level}"', 'name = f"{sid}__fixed__{a.level}"'),
    ('("doability" if a.level == "rss" else "doab_" + a.level)', '("doab_fixed_" + a.level)'),
    ('f"{sid}__isaac"', 'f"{sid}__fixed__isaac"'),
    ('runner.LIVE / "twins" / f"{sid}__level1" / "doability"', 'runner.LIVE / "twins" / f"{sid}__fixed__level1" / "doability"'),
    ('f"{BUCKET}/from_gcp/doability_level1/{sid}/doability"', 'f"{BUCKET}/fixes_staged/{sid}/as_doability/level1"'),
    ('f"{BUCKET}/from_gcp/doability_level1/{sid}/doability/goal.json"', 'f"{BUCKET}/fixes_staged/{sid}/as_doability/level1/goal.json"'),
    ('dest = f"{BUCKET}/from_gcp/doability_{a.level}/{sid}" if', 'dest = f"{BUCKET}/from_gcp/doability_{a.level}/{sid}__fixed" if'),
]
for a, b in reps:
    n = s.count(a); assert n >= 1, a; s = s.replace(a, b)
s = s.replace('"""Doability queue for one scene', '"""FIXED-SCENE VARIANT (2026-11-12, fix VM): staged fixed twin/bundle from fixes_staged/<sid>/as_doability, results to\nfrom_gcp/doability_<level>/<sid>__fixed. Otherwise as dq.py.\n\nDoability queue for one scene', 1)
Path.home().joinpath("rss/dq_fixed.py").write_text(s); print("ok")

"""A short brief per retrofit so the agent goes straight to work: the task, the scene's things with their scene.py
line numbers, the parts the triage named, and the delivered scene's current check results. No model involved."""
import csv, json, re, sys
from pathlib import Path
NAS = Path("/mnt/nas/Finished_Scenes/rss")

def brief(sid: str, hint: str) -> str:
    d = NAS / sid
    tw = d / "twin.pre_retrofit" if (d / "twin.pre_retrofit").is_dir() else d / "twin"  # the scene as delivered
    task = json.loads((tw / "task.json").read_text())
    lines = (tw / "scene.py").read_text(errors="replace").splitlines()
    things = []
    for k, l in enumerate(lines, 1):
        m = re.search(r"""name\s*=\s*f?['"]([A-Za-z0-9_./{}-]+)['"]""", l) or re.search(r"""^\s*\w+\s*=\s*rss\.(\w+)\(""", l)
        if m:
            things.append(f"  line {k}: {l.strip()[:110]}")
    checks = [f"  {c.get('measure')} {json.dumps(c.get('args'))[:60]} {c.get('op')} {c.get('value')}" for c in (task.get("success") or {}).get("checks") or []]
    try:
        ic = json.loads(((d / "isaac.pre_retrofit") if (d / "isaac.pre_retrofit").is_dir() else (d / "isaac")).joinpath("isaac_check.json").read_text())
        state = f"Isaac check of the delivered scene: {'pass' if ic.get('ok') else 'FAIL'} ({ic.get('tolerance')})"
    except Exception:
        state = "Isaac check of the delivered scene: unknown"
    mechs = [l for l in lines if re.search(r"rss\.(snap|join|screw|seal|stick|plug|button|switch)\(", l)]
    return "\n".join([
        f"BRIEF (prepared for you; trust it, open files only for what it does not say):",
        f"- Task: {task.get('instruction','')}",
        f"- Mechanism to look for: {hint}",
        f"- scene.py has {len(lines)} lines. Its things (line: definition):", *things[:60],
        *(["  (more things not listed; grep scene.py for a name)"] if len(things) > 60 else []),
        f"- Mechanisms already in scene.py: {len(mechs)}" + ("".join(f"\n  {m.strip()[:110]}" for m in mechs[:10])),
        f"- task.json success checks now:", *checks[:12],
        f"- {state}",
    ])

if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    rows = list(csv.DictReader(open(src)))
    for r in rows:
        r["mechanisms_hint"] = r["mechanisms_hint"] + "\n\n" + brief(r["scene_id"], r["mechanisms_hint"])
        if r.get("expect"):
            sys.path.insert(0, str(Path(__file__).resolve().parent)); from examples import example_for
            ex = example_for(r["expect"])
            if ex:
                r["mechanisms_hint"] += "\n\n" + ex
    w = csv.DictWriter(open(out, "w", newline=""), fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} briefs; first:\n" + rows[0]["mechanisms_hint"][:1800])

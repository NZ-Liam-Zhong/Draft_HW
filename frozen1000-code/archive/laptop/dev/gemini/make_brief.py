"""A short brief per retrofit so the agent goes straight to work: the task, the scene's things with their scene.py
line numbers, the parts the triage named, and the delivered scene's current check results. No model involved."""
import csv, json, re, sys
from pathlib import Path
NAS = Path("/mnt/nas/Finished_Scenes/rss")


RULES_V2 = """RULES FOR THIS JOB (from reviewing earlier attempts; follow them exactly):
1. Masses first. Before choosing any break_force, print the masses once:
   ./ctl eval "m=sim.model; print({str(l): round(float(x),3) for l,x in zip(m.body_label, m.body_mass.numpy()) if 'yam_' not in str(l) and x > 0})"
   break_force >= max(5 x the weight in N of the lighter part the join holds (mass x 9.81), 2 N). The Isaac check rejects < 3x.
2. Known library limits -- do NOT investigate them, do not read library or solver source to work around them:
   - rss.button / rss.switch need on= a STATIC body. A button on a hand-held object or on a hinged/moving panel cannot be
     modelled: leave it out and say so in REPORT.
   - rss.stick bonds an rss.sheet/paper that is already within a few mm of a rigid body when the scene is built: it models
     peeling ("stuck" -> "peeled"), or a sheet built in place that the task presses on. Sheet-to-sheet adhesion and sticking
     a separate piece that starts far away are not supported: leave them out and say so.
3. Time: you have 30 minutes in all. Never open files under .venv, site-packages, newton or robosimstudio internals.
   If the build or ./ctl check fails twice for a reason that is not your mechanism's own parameters, remove that one
   mechanism, keep the ones that work, write the limit in REPORT, and finish. Leave 5 minutes for the REPORT.
4. Every mechanism you add gets its mechanism_state check in task.json (the state the task leaves it in). If in the end
   you add none, scene.py and task.json stay exactly as they were and REPORT says, per candidate part, why not.
5. Scenes with cables (rss.rod), tissue/paper or cloth: mechanisms need the rigid parts on MuJoCo, and those soft kinds
   cannot run on MuJoCo. Route ALL of the scene's soft kinds together to ONE vbd backend, keeping the scene's vbd
   settings, e.g.
       _soft = rss.backend("vbd", <the scene's existing vbd keyword arguments>)
       physics = rss.MUJOCO_500HZ.with_backend("rod", _soft).with_backend("paper", _soft).with_backend("cloth", _soft)
   (only the kinds the scene has). Routing just one of them (e.g. only "paper") fails with "owned by more than one
   coupled solver entry" or KeyError in solver_mujoco. Tested 2026-11-05: snaps and screws then build and hold.
   Exception: a cable FIXED by a joint to a rigid part drags that part onto vbd; a mechanism on that part is a known
   limit (say so in REPORT). AFTER re-routing, run ./ctl check with EVERY cable/rod in --object: a cable attached or
   anchored to a rigid part can blow up when rods run on vbd beside MuJoCo (019fd4f6: wires thrown 300 m in 100 steps).
   If any cable moves more than a few cm, undo the routing and the mechanism, and report it as a known limit.
6. A screw/nut/lid/cap that STARTS AWAY from its hole (on the table, in a tray, in a hand) and is installed by the
   task: build it loose WITH its seat pose, i.e. rss.screw(..., state="loose", mated=(x, y, z, qx, qy, qz, qw)),
   mated = the part's pose in `into`'s frame when fully screwed home (axis = out of the hole, in `into`'s frame).
   Find the seat from the geometry (the hole/boss/neck position and the part's own origin), then CHECK it:
   ./ctl eval can read both bodies' poses; the seat must put the part where it sits when screwed in, not where it
   starts. Without mated the hole is wherever the part was built, so it can never seat (this broke 24 earlier
   retrofits). A screw built seated or threaded in its hole takes no mated. Task check: the end state ("seated")."""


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
            r["mechanisms_hint"] += "\n\n" + RULES_V2
    w = csv.DictWriter(open(out, "w", newline=""), fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} briefs; first:\n" + rows[0]["mechanisms_hint"][:1800])

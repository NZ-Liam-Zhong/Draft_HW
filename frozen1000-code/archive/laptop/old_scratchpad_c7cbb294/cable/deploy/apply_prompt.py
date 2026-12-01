"""apply_prompt.py <runner_dir> : targeted cable-coupling prompt edits (2026-11-07). Re-reads each file at write time,
replaces exact passages (each must occur once), backs up to .bak_cable1107, checks str.format fields of prompt.md."""
import os, shutil, string, sys

R = sys.argv[1]
PM_OLD1 = """   If the scene also has cables (`rss.rod`), paper/tissue or cloth, those cannot run on MuJoCo: route ALL of them
   together to ONE vbd backend, `_soft = rss.backend("vbd", ...)`, `physics = rss.MUJOCO_500HZ.with_backend("rod",
   _soft).with_backend("paper", _soft).with_backend("cloth", _soft)` (only the kinds present). Routing just one of
   them fails ("owned by more than one coupled solver entry", or KeyError in solver_mujoco). A cable fixed by a
   joint to a rigid part pulls that part onto vbd: a join on that part is a known limit (say so in REPORT.md).
   After routing, run `./ctl check` with EVERY cable in `--object`: a cable attached or anchored to a rigid part can
   blow up with rods on vbd beside MuJoCo (wires thrown hundreds of metres); if a cable moves more than a few cm,
   build that scene without the join and note the limit.
"""
PM_NEW1 = """   Cables (`rss.rod`) run on MuJoCo WITH the rigid parts: under `physics=rss.MUJOCO_500HZ` a rod builds as a
   ball-joint capsule chain in the parts' own island -- do not route `"rod"` to vbd (a rigid part resting on or
   fixed to a vbd cable beside MuJoCo is thrown: wires and parts went hundreds of metres). Only paper/tissue and cloth
   cannot run on MuJoCo: route those (only the kinds present) to ONE vbd backend, `_soft = rss.backend("vbd", ...)`,
   `physics = rss.MUJOCO_500HZ.with_backend("paper", _soft).with_backend("cloth", _soft)`. A scene that had
   `.with_backend("rod", _soft)` drops it (a rod with `dahl_eps_max` loses its plastic memory on MuJoCo; say so).
   A cable fixed to a rigid part (a cord moulded into a charger or plug, a lead soldered to a board or chassis, a
   cable into a connector head) is `rss.rod(..., attach=(("start", "<part>"),))` (or `"end"`, or both ends to two
   parts): the end capsule is welded to that part where both were built, the cable's pull reaches the part and the
   part may carry a mechanism (a plug into its socket, a screw, a snap). A hand-written fixed joint between a cable
   capsule and a part (a scene's own `EntityRod` subclass with `add_joint_fixed`) also works on MuJoCo; prefer
   `attach=`. An end tied to the room (a cable plugged into a wall or a fixture) is `anchors=("end",)`.
   After switching, run `./ctl check` with EVERY cable and every part near one in `--object`, and check at rest: a
   part laid out for vbd may sit inside a cable or another part, which MuJoCo pushes out hard; re-seat it (a part
   that moves more than a few mm at rest), never drop the cable.
"""
PM_OLD2 = "adhesion (a liner peeled off tape); a join on a part a cable is fixed to. Do not investigate"
PM_NEW2 = "adhesion (a liner peeled off tape). Do not investigate"

P_OLD = "   weight the joint holds up. Scenes with joins need `physics=rss.MUJOCO_500HZ` on the Scene.\n"
P_NEW = P_OLD + (
    "   Cables (`rss.rod`) in such a scene stay on MuJoCo with the parts (do not route `\"rod\"` to vbd); a cable fixed\n"
    "   to a part (a cord moulded into a charger or plug, a lead soldered to a board) is\n"
    "   `rss.rod(..., attach=((\"start\", \"<part>\"),))` (or `\"end\"`), and an end plugged into a wall or fixture is\n"
    "   `anchors=(\"end\",)`; that part may then carry its own snap, plug or screw.\n")


def fields(s):
    return sorted({(f, sp) for _, f, sp, _ in string.Formatter().parse(s) if f is not None})


def edit(path, pairs, fmt=False):
    src = open(path).read()
    if all(new in src and old not in src for old, new in pairs):
        print("already applied:", path); return
    for old, new in pairs:
        n = src.count(old)
        if n != 1: sys.exit(f"{path}: passage found {n} times, not editing: {old[:70]!r}")
    out = src
    for old, new in pairs: out = out.replace(old, new, 1)
    if fmt:
        f0, f1 = fields(src), fields(out)
        if f0 != f1: sys.exit(f"{path}: format fields changed {f0} -> {f1}")
        class _A:
            def __format__(self, spec): return "X"
        out.format(**{k: _A() for k, _ in f1})  # raises on a stray brace
        print("format fields unchanged:", f1)
    b = path + ".bak_cable1107"
    if not os.path.exists(b): shutil.copy2(path, b)
    if open(path).read() != src: sys.exit(f"{path} changed while editing; re-run")
    with open(path, "w") as fh: fh.write(out)
    print("edited", path, len(src), "->", len(out))


edit(os.path.join(R, "prompt_mechanisms.md"), [(PM_OLD1, PM_NEW1), (PM_OLD2, PM_NEW2)])
edit(os.path.join(R, "prompt.md"), [(P_OLD, P_NEW)], fmt=True)

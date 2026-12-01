"""fix_rules.py -- may a fix that removes objects or softens materials auto-deliver? (user-approved rules, 2026-11-06)

usage: fix_rules.py OLD_SCENE_PY NEW_SCENE_PY TASK_JSON NOTE_FILE [OLD_BODIES NEW_BODIES OLD_SOFT NEW_SOFT]
Prints JSON {"verdict": "OK"|"HOLD", "why": [...], "changes": [...]}; exit 0 for OK, 1 for HOLD.

Rules:
  Removing objects is allowed when every removed object is not named in task.json (phases, checks) or in a mechanism,
  the fix loses <= 10% of the rigid bodies and of the soft pieces, and the note says what was removed.
  Softening is allowed when each stiffness value drops by at most 3x, is not on a mechanism/task part (break force,
  crack torque, seal/snap/plug parameters, or a line naming a task object), and the note mentions it.
  Anything else (bigger removals/softening, task objects, unrecorded changes) is held for review.
  Order the fix agents should follow: layout/spacing/contact distance/resolution first, then removing clutter, then
  softening within these bounds.
"""
import json, re, sys
from pathlib import Path

old_src = Path(sys.argv[1]).read_text(errors="replace")
new_src = Path(sys.argv[2]).read_text(errors="replace")
task_txt = Path(sys.argv[3]).read_text(errors="replace") if Path(sys.argv[3]).exists() else ""
note = Path(sys.argv[4]).read_text(errors="replace").lower() if Path(sys.argv[4]).exists() else ""
counts = [int(x) for x in sys.argv[5:9]] if len(sys.argv) >= 9 else None

KINDS = "snap|join|screw|seal|stick|plug|button|switch|latch"
# objects: the first string argument of an object-making call (body/part helpers too)
OBJ = re.compile(r"(?:scene\.add\(\s*)?(?:rss\.\w+|\bbody|\bpart|\bbox|\bsheet|\bpaper|\brod|\bbag|\bcloth|\bmesh)\(\s*f?['\"]([A-Za-z_][\w{}]*)['\"]")
MECH = re.compile(r"rss\.(" + KINDS + r")\(([^)]*)\)", re.S)


def code(src):
    return "\n".join(l for l in src.splitlines() if not l.lstrip().startswith("#"))


def objects(src):
    return {m.group(1) for m in OBJ.finditer(code(src))
            if not re.search(r"rss\.(" + KINDS + r")\(", m.group(0))}


def mech_parts(src):
    out = set()
    for m in MECH.finditer(code(src)):
        out |= set(re.findall(r"['\"]([A-Za-z_][\w{}]*)(?:/[^'\"]*)?['\"]", m.group(2)))
    return out


task_names = set(re.findall(r"['\"]([A-Za-z_]\w*)['\"]", task_txt))
protected = task_names | mech_parts(old_src)
why, changes = [], []

# --- removed objects
gone = sorted(objects(old_src) - objects(new_src))
if gone:
    hit = [g for g in gone if g in protected or any(g.split("{")[0] and g.split("{")[0] in p for p in protected)]
    changes.append("removed objects: " + ", ".join(gone))
    if hit:
        why.append("removed task/mechanism objects: " + ", ".join(hit))
    if not any(w in note for w in ("remov", "delet", "dropped")):
        why.append("objects removed but the note does not record it")
if counts:
    ob, nb, od, nd = counts
    if nb * 10 < ob * 9 or nd * 10 < od * 9:
        why.append(f"more than 10% lost (bodies {ob}->{nb}, soft pieces {od}->{nd})")

# --- softening
STIFF = r"(tri_ke|tri_ka|edge_ke|bend_ke|bending_ke|shell_young|young|youngs_modulus|stiffness|stretch_ke|k_stretch|k_bend)"
TASKP = r"(break_force|break_torque|crack_torque|hold_force|peel_force|thread_friction|seal_force)"
NUM = r"([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)"


def vals(src, key):
    out = []
    for l in code(src).splitlines():
        for k, x in re.findall(key + r"\s*=\s*" + NUM, l):
            out.append((k, float(x), l))
    return out


def by_key(rows):
    d = {}
    for k, x, l in rows:
        d.setdefault(k, []).append((x, l))
    return d


ov, nv = by_key(vals(old_src, STIFF)), by_key(vals(new_src, STIFF))
for k in set(ov) & set(nv):
    o, n = sorted(x for x, _ in ov[k]), sorted(x for x, _ in nv[k])
    if min(n) < min(o) - 1e-12 or max(n) < max(o) - 1e-12:
        f = max(min(o) / min(n) if min(n) > 0 else 1e9, max(o) / max(n) if max(n) > 0 else 1e9)
        changes.append(f"{k} softened up to {f:.2g}x ({min(o):g}..{max(o):g} -> {min(n):g}..{max(n):g})")
        if f > 3.0 + 1e-9:
            why.append(f"{k} softened {f:.2g}x (> 3x)")
        lines = [l for x, l in nv[k] if x < min(o) - 1e-12]
        named = sorted({t for l in lines for t in protected if len(t) > 3 and re.search(r"\b" + re.escape(t) + r"\b", l)})
        if named:
            why.append(f"{k} softened on a task/mechanism part ({', '.join(named[:4])})")
        if not any(w in note for w in ("soften", "softer", "stiffness", "stiffer")):
            why.append("material softened but the note does not record it")
ot, nt = by_key(vals(old_src, TASKP)), by_key(vals(new_src, TASKP))
for k in set(ot) & set(nt):
    if min(x for x, _ in nt[k]) < min(x for x, _ in ot[k]) - 1e-12:
        why.append(f"{k} reduced (a mechanism/task property)")

print(json.dumps({"verdict": "HOLD" if why else "OK", "why": why, "changes": changes}))
sys.exit(1 if why else 0)

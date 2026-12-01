import re, sys, shutil
R = "/autodl-fs/data/rss/shared/rss_real2sim_pipeline/runner/"
# ---------------- retry.py: prompt rule 2 + bounded guard
p = R + "retry.py"; s = open(p).read(); shutil.copy(p, p + ".bak_fixrules1106")
old2 = """2. Do not remove, rename, merge or shrink-to-nothing anything. Every thing in the scene stays, at its size.
3. Do not change what a thing is made of (a cloth stays cloth, a rope a rope) to dodge the check."""
new2 = """2. Do not rename, merge or shrink-to-nothing anything. Removing is allowed only for background clutter (user rule \\
2026-11-06): a thing not named in task.json or in any mechanism, never touched in the clip, at most 10% of the \\
things, and only after moving/re-seating/re-spacing it failed. Name each removed thing and why in "## Repair".
3. Do not change what a thing is made of (a cloth stays cloth, a rope a rope) to dodge the check. Softening a \\
material (stiffness, Young's modulus, bend stiffness) is allowed only as a last resort, by at most 3x from this \\
build's value, keeping a realistic value for that material, never on a task or mechanism part (break, crack, seal \\
or snap forces, or the thing the task is about); write the old and new value and why in "## Repair"."""
assert s.count(old2) == 1, "rule text"; s = s.replace(old2, new2)
oldg = s[s.index("def guard(before: dict, after: dict, man_before: dict, man_after: dict) -> list[str]:"):]
oldg = oldg[:oldg.index("    return out\n") + len("    return out\n")]
newg = '''def guard(before: dict, after: dict, man_before: dict, man_after: dict, twin=None, changes: list | None = None) -> list[str]:
    """Rule breaks of a repair: things removed, free things frozen, deformables made rigid, materials softened.
    Since 2026-11-06 (user rule) a repair may remove background clutter (not named in task.json or a mechanism,
    <= 10% of the things, named in REPORT.md "## Repair") and soften a cloth by <= 3x (noted there); those go to
    ``changes`` instead of breaking the rules. Without ``twin`` the old strict rule applies."""
    if not before or not after:
        return []  # cannot tell; the gates decide
    out = []
    note, protected = "", set()
    if twin is not None:
        from pathlib import Path as _P
        t = _P(twin)
        try:
            rep = (t / "REPORT.md").read_text(errors="replace")
            note = rep[rep.find("## Repair"):].lower() if "## Repair" in rep else ""
        except Exception:
            pass
        try:
            protected |= set(re.findall(r"['\\"]([A-Za-z_]\\w*)['\\"]", (t / "task.json").read_text(errors="replace")))
            src = (t / "scene.py").read_text(errors="replace")
            for m in re.finditer(r"rss\\.(snap|join|screw|seal|stick|plug|button|switch|latch)\\(([^)]*)\\)", src, re.S):
                protected |= set(re.findall(r"['\\"]([A-Za-z_][\\w{}]*)(?:/[^'\\"]*)?['\\"]", m.group(2)))
        except Exception:
            pass
    objs_b = set(man_before.get("objects") or [])
    gone = sorted(objs_b - set(man_after.get("objects") or []))
    n_free = sum(k in ("dynamic", "deformable") for k in before.values()) or 1
    lost_free = [p for p, k in before.items() if after.get(p) is None and k in ("dynamic", "deformable")]
    ok_remove = (twin is not None and not [g for g in gone if g in protected]
                 and len(gone) <= 0.10 * max(len(objs_b), 1) and len(lost_free) <= 0.10 * n_free
                 and any(w in note for w in ("remov", "delet", "dropped")))
    if gone:
        if ok_remove:
            if changes is not None: changes.append(f"removed clutter: {', '.join(gone[:10])}")
        else:
            out.append(f"removed things: {', '.join(gone[:10])}")
    for path, kind in before.items():
        new = after.get(path)
        if new is None:
            if kind in ("dynamic", "deformable") and not ok_remove:
                out.append(f"removed {path}")
        elif kind == "dynamic" and new != "dynamic":
            out.append(f"froze {path} ({new})")
        elif kind == "deformable" and new != "deformable":
            out.append(f"made {path} {new}")
    cb, ca = man_before.get("cloth") or {}, man_after.get("cloth") or {}
    for path, b in cb.items():
        a = ca.get(path)
        if not isinstance(a, dict) or not isinstance(b, dict):
            continue
        for key in ("youngsModulus", "surfaceBendStiffness"):
            vb, va = (b.get("written") or {}).get(key), (a.get("written") or {}).get(key)
            if not vb or not va or va >= vb * (1 - 1e-9):
                continue
            f = vb / va
            if f > 3.0 or twin is None or not any(w in note for w in ("soften", "softer", "stiffness", "stiffer")):
                out.append(f"softened {path} {key} {f:.2g}x" + (" (> 3x)" if f > 3.0 else " (not noted in ## Repair)"))
            elif changes is not None:
                changes.append(f"softened {path} {key} {f:.2g}x")
    return out
'''
s = s.replace(oldg, newg)
if not re.search(r"^import re\b|^import .*\bre\b", s, re.M):
    s = "import re\n" + s
open(p, "w").write(s)
# ---------------- runner.py: pass the twin, record allowed changes
p = R + "runner.py"; s = open(p).read(); shutil.copy(p, p + ".bak_fixrules1106")
oldc = """            v = retry.guard(before[0], after[0], before[1], after[1])
            if v:"""
newc = """            ch = []
            v = retry.guard(before[0], after[0], before[1], after[1], twin=LIVE / "twins" / name, changes=ch)
            if ch:  # removals/softening within the user-approved bounds (2026-11-06): recorded, not a rule break
                rec["verdict"]["repair_changes"] = ch
                log(f"{name}: repair changes within the rules: {'; '.join(ch)[:300]}")
            if v:"""
assert s.count(oldc) == 1, "call site"; s = s.replace(oldc, newc); open(p, "w").write(s)
print("patched")

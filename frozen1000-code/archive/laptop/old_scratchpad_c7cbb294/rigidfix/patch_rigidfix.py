"""patch_rigidfix.py <runner_dir>: targeted repair for 'rigid object built soft' (user-approved 2026-11-07).
- runner.py: the eval object checklist's rigid-built-soft failure is 'local' (a fidelity repair, whose prompt already
  says to rebuild those objects rigid) instead of 'scene_wide' (a fresh build); the repair's guard gets the names.
- retry.py guard(..., allow_rigid=names): deformables of exactly those entities made rigid or replaced by a rigid body
  are recorded as changes, not rule breaks; every other rule is unchanged.
"""
import sys
from pathlib import Path

d = Path(sys.argv[1])
r = (d / "runner.py").read_text()
old1 = '''rec["verdict"] = dict(v, **{"class": "scene_wide" if g["rigid_as_soft"] else "local",'''
new1 = '''rec["verdict"] = dict(v, **{"class": "local",  # rigid-built-soft too: a targeted repair (2026-11-07)'''
assert r.count(old1) == 1, "runner old1"
r = r.replace(old1, new1)
old2 = '''            v = retry.guard(before[0], after[0], before[1], after[1], twin=LIVE / "twins" / name, changes=ch)'''
new2 = '''            _fo = (prev.get("verdict") or {}).get("fidelity_objects") or {}
            _allow = {str(b).split(" (")[0] for x in (_fo.get("rigid_as_soft") or []) for b in (x.get("built_as") or [])}
            v = retry.guard(before[0], after[0], before[1], after[1], twin=LIVE / "twins" / name, changes=ch,
                            allow_rigid=_allow)'''
assert r.count(old2) == 1, "runner old2"
r = r.replace(old2, new2)
(d / "runner.py").write_text(r)

t = (d / "retry.py").read_text()
old3 = '''def guard(before: dict, after: dict, man_before: dict, man_after: dict, twin=None, changes: list | None = None) -> list[str]:'''
new3 = '''def guard(before: dict, after: dict, man_before: dict, man_after: dict, twin=None, changes: list | None = None,
          allow_rigid=None) -> list[str]:'''
assert t.count(old3) == 1, "retry old3"
t = t.replace(old3, new3)
old4 = '''    objs_b = set(man_before.get("objects") or [])'''
new4 = '''    # 2026-11-07 (user-approved): the eval object checklist named these entities "rigid built soft"; a repair that
    # makes them rigid (or replaces their soft pieces with a rigid body) does what was asked, not a rule break.
    allow = {a for a in (allow_rigid or ()) if a}
    def _allowed(p):
        return any(f"/{a}/" in p + "/" or p.endswith(f"/{a}") for a in allow)
    if allow:
        conv = [p for p, k in before.items() if k == "deformable" and _allowed(p) and after.get(p) != "deformable"]
        if conv and changes is not None:
            changes.append(f"made rigid as the object checklist asked: {', '.join(sorted(allow))} ({len(conv)} soft pieces)")
        before = {p: k for p, k in before.items() if not (k == "deformable" and _allowed(p))}
    objs_b = set(man_before.get("objects") or [])'''
assert t.count(old4) == 1, "retry old4"
t = t.replace(old4, new4)
old5 = '''    gone = sorted(objs_b - set(man_after.get("objects") or []))'''
new5 = '''    gone = sorted(g for g in objs_b - set(man_after.get("objects") or []) if g not in allow)'''
assert t.count(old5) == 1, "retry old5"
t = t.replace(old5, new5)
(d / "retry.py").write_text(t)
print("patched")

from pathlib import Path
p = Path("robosimstudio/scene/mechanisms.py"); s = p.read_text()
old = """        if getattr(spec, "mated", None) is not None:  # parts built apart: the pose they join at, b in a's frame
            rel = np.asarray(spec.mated, dtype=np.float64)
"""
new = """        if getattr(spec, "mated", None) is not None:  # parts built apart: the pose they join at, b in a's frame
            rel = np.asarray(spec.mated, dtype=np.float64)
            if a < 0:  # PROTOTYPE 2026-11-12: a body-less static part (a slab) has a frame too -- its xform;
                # `mated` is given in it, as for a body, so compose it (it was taken as a world pose: in the floor)
                rel = _static_frame_compose(entities, spec.a, rel)
"""
assert s.count(old) == 1; s = s.replace(old, new)
helper = '''

def _static_frame_compose(entities, part, rel):
    """``rel`` (given in a static entity's frame) in the world: its spec xform composed with ``rel``."""
    from robosimstudio.core.mechanisms import _pose_mul
    name = str(part).partition("/")[0]
    ent = next((e for e in entities if getattr(e, "name", None) == name), None)
    xf = getattr(getattr(ent, "spec", None), "xform", None)
    if xf is None or len(tuple(xf)) != 7:
        return rel
    return _pose_mul(np.asarray(tuple(xf), dtype=np.float64), np.asarray(rel, dtype=np.float64))
'''
i = s.index("\ndef resolve_part("); s = s[:i] + helper + s[i:]
p.write_text(s); print("patched")

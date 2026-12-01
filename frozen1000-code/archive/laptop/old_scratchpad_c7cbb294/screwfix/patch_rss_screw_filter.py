"""RSS library patch (2026-11-06): a screw does not collide with its host. A seated or threaded screw sits in its
host's bore; a host whose colliders have no bore (box shells, convex hulls -- most twins) pushed the seated shank
out, so the screw could never seat (019ff662: pushed out 9.4 mm). Same filtering as a button against its device.
Apply: python3 patch_rss_screw_filter.py <robosimstudio/scene/mechanisms.py>"""
import sys
p = sys.argv[1]; t = open(p).read()
assert "_filter_screw_host" not in t
old = '''        if getattr(spec, "type", "") == "screw":
            built.append(_add_screw(builder, spec, a, b, rel, add_row))
            continue'''
assert old in t
new = '''        if getattr(spec, "type", "") == "screw":
            built.append(_add_screw(builder, spec, a, b, rel, add_row))
            _filter_screw_host(builder, entities, spec, a, b)
            continue'''
t = t.replace(old, new, 1)
anchor = "def _add_screw(builder: newton.ModelBuilder, spec: Any, a: int, b: int, rel: np.ndarray, add_row) -> Mechanism:"
assert anchor in t
helper = '''def _filter_screw_host(builder: newton.ModelBuilder, entities: Sequence[Any], spec: Any, a: int, b: int) -> None:
    """No contacts between a screw and its host (2026-11-06): seated or threaded, the screw's shank lies inside the
    host's bore, and a host collider without a bore (a box shell, a convex hull) would push it out, so it could
    never seat. A static host is the world (-1): its own entity's shapes are filtered, not the whole world's."""
    shape_body = np.asarray(builder.shape_body)
    mine = np.flatnonzero(shape_body == b)
    if a >= 0:
        theirs = np.flatnonzero(shape_body == a)
    else:
        owner = _entity(entities, str(spec.a).partition("/")[0], spec.name)
        theirs = np.asarray(owner.range.shape_indices, dtype=np.int64).reshape(-1)
    for x in mine:
        for y in theirs:
            builder.add_shape_collision_filter_pair(int(x), int(y))


'''
t = t.replace(anchor, helper + anchor, 1)
open(p, "w").write(t); print("rss patched")

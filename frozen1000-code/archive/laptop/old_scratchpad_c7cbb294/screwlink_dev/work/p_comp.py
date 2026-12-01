p = "work/compiler.py"; s = open(p).read()
def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (old[:80], s.count(old))
    s = s.replace(old, new)
rep("from .mechanisms import add_mechanism_rows, device_mounts, mounting, order_for_mounts",
    "from .mechanisms import add_mechanism_rows, device_mounts, mounting, order_for_mounts, screw_links")
rep('''        entity = _make_entity(spec, arrangement)
        entity.frame = frame
        if replicated and hasattr(entity, "replicated"):''',
'''        entity = _make_entity(spec, arrangement)
        entity.frame = frame
        _tell_screw_links(entity, request, dynamics)
        if replicated and hasattr(entity, "replicated"):''')
rep('''        entity = _make_entity(spec, arrangement, gripper_span=gripper_span)
        entity.frame = frame
        entity.embodiment = embodiment''',
'''        entity = _make_entity(spec, arrangement, gripper_span=gripper_span)
        entity.frame = frame
        entity.embodiment = embodiment
        _tell_screw_links(entity, request, dynamics)''')
rep('''def _make_entity(spec, arrangement=None, *, gripper_span: float = 0.08) -> Entity:''',
'''def _tell_screw_links(entity: Entity, request, dynamics: bool) -> None:
    """An articulated asset hears which of its bodies an ``rss.screw`` turns (``EntityArticulated.screw_links``):
    it cuts each loose from its joints at import, so the screw holds a free part rather than a link."""
    if not dynamics or not hasattr(entity, "screw_links"):
        return
    links = screw_links(getattr(request, "mechanisms", ()) or ())
    entity.screw_links = dict(links.get(getattr(entity, "name", None), {}))


def _make_entity(spec, arrangement=None, *, gripper_span: float = 0.08) -> Entity:''')
open(p, "w").write(s)
print("compiler patched")

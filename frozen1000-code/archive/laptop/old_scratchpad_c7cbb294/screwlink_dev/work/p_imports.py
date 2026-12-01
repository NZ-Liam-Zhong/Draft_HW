p = "work/imports.py"; s = open(p).read()
anchor = "def split_articulations(stage: Any, *, fix_one_tree: bool = False, verbose: bool = False) -> dict[str, list[str]]:"
assert s.count(anchor) == 1
helper = '''def detach_bodies(stage: Any, names: Iterable[str], *, verbose: bool = False) -> dict[str, list[str]]:
    """Cut each named body loose from the joints that hold it: it imports as a free part of its own.

    A screw (``rss.screw``) whose part is a link of the asset -- a terminal screw on a revolute spindle, a bolt
    jointed into a lid -- is a free body to the screw mechanism: its rows lock the four off-axis freedoms and walk
    the axial one along the helix, and a crack or an unthreading lets it come out. A joint left holding the link
    pins its axial travel (no helix, no unthreading, no loose state, no thread friction) and, exported, closes a
    second loop around the screw's own joints that PhysX fights (2026-11-07, 019fe064: the screw turned 0.86 rad
    and the device moved 12 mm at rest in Isaac). Each such joint is deactivated on the session layer, so
    :func:`split_articulations` makes the body its own tree -- a loose part of the asset, as a jar's lid is --
    placed with the asset.

    ``names`` match a rigid body's whole path or its prim name, as
    :func:`~robosimstudio.scene.mechanisms.resolve_part` matches a label.

    Returns:
        ``{"detached_joints": [joint path, ...], "detached_bodies": [body path, ...]}``.

    Raises:
        ValueError: A name matches no rigid body or several, or a joint to cut is an instance proxy.
    """
    from pxr import Sdf, Usd, UsdPhysics

    changed: dict[str, list[str]] = {"detached_joints": [], "detached_bodies": []}
    names = [str(n) for n in names if str(n)]
    if not names:
        return changed
    prims = list(Usd.PrimRange(stage.GetPseudoRoot(), Usd.TraverseInstanceProxies()))
    bodies = [p for p in prims if p.HasAPI(UsdPhysics.RigidBodyAPI)]
    is_body = {str(p.GetPath()) for p in bodies}
    targets: set[str] = set()
    for name in names:
        hits = [str(p.GetPath()) for p in bodies if str(p.GetPath()) == name or p.GetName() == name]
        if len(hits) != 1:
            raise ValueError(
                f"{stage.GetRootLayer().identifier}: {len(hits)} rigid bodies called {name!r} to cut loose for a "
                f"screw; its bodies are {sorted(p.GetName() for p in bodies)}"
            )
        targets.add(hits[0])

    def owner(paths) -> str:
        path = Sdf.Path(paths[0]) if paths else Sdf.Path.emptyPath
        while not path.isEmpty and path != Sdf.Path.absoluteRootPath:
            if str(path) in is_body:
                return str(path)
            path = path.GetParentPath()
        return ""

    for prim in prims:
        if not prim.IsA(UsdPhysics.Joint):
            continue
        joint = UsdPhysics.Joint(prim)
        ends = {owner(joint.GetBody0Rel().GetTargets()), owner(joint.GetBody1Rel().GetTargets())}
        if not ends & targets:
            continue
        if prim.IsInstanceProxy():
            raise ValueError(f"{prim.GetPath()} holds a screw's part but is inside an instance; it cannot be cut loose")
        prim.SetActive(False)
        changed["detached_joints"].append(str(prim.GetPath()))
    changed["detached_bodies"] = sorted(targets)
    if verbose and changed["detached_joints"]:
        print(f"[usd] cut loose for screws: {changed['detached_bodies']} (joints {changed['detached_joints']})")
    return changed


'''
s = s.replace(anchor, helper + anchor)
old_sig = '''    material_subsets: bool = False,
    verbose: bool = False,
    **kwargs: Any,
) -> dict[str, Any]:
    """``add_usd`` with the custom-attribute re-key applied to its collapse.'''
assert s.count(old_sig) == 1
s = s.replace(old_sig, '''    material_subsets: bool = False,
    detach: Iterable[str] = (),
    verbose: bool = False,
    **kwargs: Any,
) -> dict[str, Any]:
    """``add_usd`` with the custom-attribute re-key applied to its collapse.''')
old_doc = '''        material_subsets: Draw a mesh collider bound to several materials in
            one visual shape per material (:func:`draw_material_subsets`).'''
assert s.count(old_doc) == 1
s = s.replace(old_doc, old_doc + '''
        detach: Rigid bodies to cut loose from their joints first, each to import
            as a free part (:func:`detach_bodies`): a screw's part that is a link.''')
old_call = '''    if engine_variant:
        changed["variant"] = select_engine_variant(stage, engine_variant, verbose=verbose)
    if articulate:'''
assert s.count(old_call) == 1
s = s.replace(old_call, '''    if engine_variant:
        changed["variant"] = select_engine_variant(stage, engine_variant, verbose=verbose)
    detached = detach_bodies(stage, detach, verbose=verbose) if detach else {}
    changed.update(detached)
    if articulate:''')
old_ret = '''    if material_subsets:
        results["material_subset_shapes"] = draw_material_subsets('''
assert s.count(old_ret) == 1
s = s.replace(old_ret, '''    if detached:
        results["detached_joints"] = list(detached.get("detached_joints", ()))
        results["detached_bodies"] = list(detached.get("detached_bodies", ()))
''' + old_ret)
open(p, "w").write(s)
print("imports patched")

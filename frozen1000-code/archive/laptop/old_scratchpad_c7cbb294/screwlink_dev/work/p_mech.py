p = "work/mechanisms.py"; s = open(p).read()
def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (old[:80], s.count(old))
    s = s.replace(old, new)

rep('''def device_mounts(specs: Sequence[Any]) -> dict[str, Any]:''',
'''def screw_links(specs: Sequence[Any]) -> dict[str, dict[str, str]]:
    """Entity name -> {part body -> host body} for every ``rss.screw`` whose part names a body (``"entity/body"``).

    Such a part may be a link of an articulated asset (a terminal screw on its spindle joint); the asset cuts
    it loose from its joints at import, so the screw holds a free body (:func:`~robosimstudio.scene.build.imports.
    detach_bodies`). The host is the body ``into`` names when it is in the same asset (``""`` otherwise, or for
    the asset's root), so a part cut loose from a link rides that link. An asset that is not articulated, or a
    body that is already free, is unaffected (nothing holds it).
    """
    out: dict[str, dict[str, str]] = {}
    for spec in specs:
        if getattr(spec, "type", "") != "screw":
            continue
        entity, _, body = str(spec.b).partition("/")
        if not body:
            continue
        host_entity, _, host_body = str(spec.a or "").partition("/")
        out.setdefault(entity, {})[body] = host_body if host_entity == entity else ""
    return out


def device_mounts(specs: Sequence[Any]) -> dict[str, Any]:''')

rep('''def _body_pose(builder: newton.ModelBuilder, body: int) -> np.ndarray | None:
    if body < 0:
        return None
    return np.asarray(builder.body_q[body], dtype=np.float64).reshape(7)
''',
'''def _body_pose(builder: newton.ModelBuilder, body: int) -> np.ndarray | None:
    if body < 0:
        return None
    return np.asarray(builder.body_q[body], dtype=np.float64).reshape(7)


def _start_pose(builder: newton.ModelBuilder, body: int) -> np.ndarray | None:
    """``body``'s pose at the coordinates its joints start at: a link's, through its revolute, prismatic and fixed
    joints from the first free (or world) ancestor -- where the reset's forward kinematics puts it.

    ``builder.body_q`` is a link's pose as the asset authored it, not where its JointSpec starts it: a screw into
    a hinged lid built open (2026-11-07) would take its seat against the closed lid, and the first step's weld
    would drag it there. A body with no such joint (free, or any other kind on the way) keeps ``body_q``.
    """
    if body < 0:
        return None
    from robosimstudio.core.math import compose_xforms
    from robosimstudio.core.mechanisms import quat_from_axis_angle

    kinds = {int(newton.JointType.REVOLUTE), int(newton.JointType.PRISMATIC), int(newton.JointType.FIXED)}
    parent_joint = {int(c): j for j, c in enumerate(builder.joint_child)}
    chain, b = [], int(body)
    while b >= 0 and b in parent_joint:
        j = parent_joint[b]
        if int(builder.joint_type[j]) not in kinds:
            break
        chain.append(j)
        b = int(builder.joint_parent[j])
    if not chain or (b >= 0 and b in parent_joint and int(builder.joint_type[parent_joint[b]]) != int(newton.JointType.FREE)):
        return _body_pose(builder, body)
    pose = _body_pose(builder, b) if b >= 0 else np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0])
    for j in reversed(chain):
        x_p = np.asarray(builder.joint_X_p[j], dtype=np.float64).reshape(7)
        x_c = np.asarray(builder.joint_X_c[j], dtype=np.float64).reshape(7)
        motion = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0])
        kind = int(builder.joint_type[j])
        if kind != int(newton.JointType.FIXED):
            q = float(builder.joint_q[int(builder.joint_q_start[j])])
            axis = np.asarray(builder.joint_axis[int(builder.joint_qd_start[j])], dtype=np.float64).reshape(3)
            if kind == int(newton.JointType.REVOLUTE):
                motion[3:7] = quat_from_axis_angle(axis, q)
            else:
                motion[:3] = axis * q
        inv_c = relative_pose(x_c, None)
        pose = compose_xforms(compose_xforms(compose_xforms(pose, x_p), motion), inv_c)
    return pose
''')

rep('''        rel = relative_pose(_body_pose(builder, a), _body_pose(builder, b))
        if getattr(spec, "mated", None) is not None:''',
'''        if getattr(spec, "type", "") == "screw":
            # a host (or screw) that is a link stands where its joints start it, not where the asset drew it;
            # a screw part cut loose from a link rides it, so it keeps the asset's pose relative to it
            rel = relative_pose(_start_pose(builder, a), _start_pose(builder, b))
            ride = _rides(entities, spec, a)
            if ride is not None:
                rel = ride
        else:
            rel = relative_pose(_body_pose(builder, a), _body_pose(builder, b))
        if getattr(spec, "mated", None) is not None:''')

rep('''def _filter_screw_host(''',
'''def _rides(entities: Sequence[Any], spec: Any, a: int) -> np.ndarray | None:
    """A screw part cut loose from a link, on that link: its pose in the host's frame as the asset drew it (the
    entity places it there, :meth:`EntityArticulated._place_on_hosts`); ``None`` for any other screw."""
    name = str(spec.b).partition("/")[0]
    entity = next((e for e in entities if getattr(e, "name", None) == name), None)
    for part in getattr(entity, "_loose", None) or ():
        if part.get("host") == int(a) and part.get("screw") == str(spec.b).partition("/")[2]:
            return np.asarray(part["rel"], dtype=np.float64)
    return None


def _filter_screw_host(''')
open(p, "w").write(s)
print("mechanisms patched")

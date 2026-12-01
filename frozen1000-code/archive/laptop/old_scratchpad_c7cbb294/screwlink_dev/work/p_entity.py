p = "work/entity.py"; s = open(p).read()
def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (old[:80], s.count(old))
    s = s.replace(old, new)

rep('''        self.parts: dict[str, int] = {}
        self.joints: dict[str, int] = {}
        """Joint name -> template joint index, the prismatic and revolute ones."""''',
'''        self.parts: dict[str, int] = {}
        self.joints: dict[str, int] = {}
        """Joint name -> template joint index, the prismatic and revolute ones."""
        self.screw_links: dict[str, str] = {}
        """Set by the compiler before the build: part -> host (``""`` when the host is not this asset's) for each
        ``rss.screw`` whose part is one of this asset's bodies. Each is cut loose from its joints at import
        (:func:`~robosimstudio.scene.build.imports.detach_bodies`) and is a loose part, placed on its host."""
        self.detached_joints: dict[str, str] = {}
        """Joint name -> the stage path of each joint cut loose for a screw (its JointSpec, if any, is moot)."""''')

rep('''        bodies_before, joints_before = builder.body_count, builder.joint_count
        add_usd_stage(
            builder,
            path,
            xform=xform,
            floating=not spec.fixed_base,
            enable_self_collisions=spec.self_collide,
            material_subsets=True,
            skip_mesh_approximation=spec.asset.skip_mesh_approximation,
        )''',
'''        bodies_before, joints_before = builder.body_count, builder.joint_count
        links = dict(getattr(self, "screw_links", None) or {})
        imported = add_usd_stage(
            builder,
            path,
            xform=xform,
            floating=not spec.fixed_base,
            enable_self_collisions=spec.self_collide,
            material_subsets=True,
            skip_mesh_approximation=spec.asset.skip_mesh_approximation,
            detach=tuple(links),
        )
        self.detached_joints = {
            joint_name(str(p)): str(p) for p in (imported or {}).get("detached_joints", ()) if links
        }''')

rep('''        self.root_offset = offset(self.body)
        # Every other root is a part no joint holds to the first -- a jar's lid. Each is free,
        # and placed with the asset from where the asset puts it.
        self._loose = [
            {
                "coord": int(builder.joint_q_start[j]),
                "dof": int(builder.joint_qd_start[j]),
                "articulation": int(builder.joint_articulation[j]),
                "joint": int(j),
                "offset": offset(int(builder.joint_child[j])),
            }
            for j in roots[1:]
        ]
''',
'''        self.root_offset = offset(self.body)
        # Every other root is a part no joint holds to the first -- a jar's lid. Each is free,
        # and placed with the asset from where the asset puts it.
        self._loose = [
            {
                "coord": int(builder.joint_q_start[j]),
                "dof": int(builder.joint_qd_start[j]),
                "articulation": int(builder.joint_articulation[j]),
                "joint": int(j),
                "offset": offset(int(builder.joint_child[j])),
            }
            for j in roots[1:]
        ]
        if links:
            self._place_on_hosts(builder, links, bodies_before)
''')

# helper method placed before _apply_joint_specs
rep('''    def _apply_joint_specs(self, builder: newton.ModelBuilder) -> None:
        """Write each :class:`~robosimstudio.specs.JointSpec`'s overrides onto the joint it names."""''',
'''    def _place_on_hosts(self, builder: newton.ModelBuilder, links: dict[str, str], first: int) -> None:
        """A screw's part cut loose from a link rides that link: placed at reset where the host link stands.

        Its pose in the host's frame is the asset's (both as imported). A host that is the root part needs
        nothing more -- the asset's offset is that already -- so only a part on another link is marked
        (``host``, ``rel``) for :meth:`reset` to place after the host's joints are set.
        """
        from robosimstudio.core.mechanisms import relative_pose

        def body_of(name: str) -> int:
            hits = [
                b
                for b in range(first, builder.body_count)
                if builder.body_label[b] == name or builder.body_label[b].split("/")[-1] == name
            ]
            return hits[0] if len(hits) == 1 else -1

        for part in self._loose:
            child = int(builder.joint_child[part["joint"]])
            name = next((n for n in links if body_of(n) == child), None)
            if name is None:
                continue
            part["screw"] = name
            host = body_of(links[name]) if links[name] else -1
            if host >= 0 and host != self.body:
                part["host"] = int(host)
                part["rel"] = relative_pose(
                    np.asarray(builder.body_q[host], dtype=np.float64), np.asarray(builder.body_q[child], dtype=np.float64)
                )

    def _apply_joint_specs(self, builder: newton.ModelBuilder) -> None:
        """Write each :class:`~robosimstudio.specs.JointSpec`'s overrides onto the joint it names."""''')

rep('''        for joint in self.spec.joints:
            if joint.name not in self.joints:
                raise ValueError(''',
'''        for joint in self.spec.joints:
            if joint.name not in self.joints and joint.name in self.detached_joints:
                # The joint held a screw's part and was cut loose for it: the screw mechanism turns it now.
                warnings.warn(
                    f"articulated {self.spec.name!r}: joint {joint.name!r} holds a screw's part and was cut loose "
                    "for the rss.screw; its JointSpec is ignored (the screw's thread friction turns it)",
                    stacklevel=2,
                )
                continue
            if joint.name not in self.joints:
                raise ValueError(''')

rep('''            block.assign(values)
        self._forward(model, pipeline, world)
''',
'''            block.assign(values)
        self._forward(model, pipeline, world)
        if any("host" in part for part in self._loose):
            self._ride_hosts(pipeline, world, q0, shift_q)

    def _ride_hosts(self, pipeline, world: int, q0: int, shift_q: int) -> None:
        """Put each screw part cut loose from a link where its host link stands now, then FK again."""
        first = self.worlds.body(0, world) if self.worlds is not None else 0
        hosts = pipeline.state_0.body_q.numpy()
        for state in (pipeline.state_0, pipeline.state_1):
            if state is None:
                continue
            for part in self._loose:
                if "host" not in part:
                    continue
                host = np.asarray(hosts[first + part["host"]], dtype=np.float64)
                c = part["coord"] + shift_q
                block = state.joint_q[c : c + 7]
                block.assign(compose_xforms(host, part["rel"])[:7].astype(np.float32))
        self._forward(self.stepping_model or self.model, pipeline, world)
''')
open(p, "w").write(s)
print("entity patched")

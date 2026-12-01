"""Local prestressed closed band: the stock Cosserat rod with an explicit natural length.

The band's rest circumference is smaller than its starting circumference. Only
initial strain is added: after construction all points are free and all forces
come from elasticity, gravity and contact. No joints to tags or the world.
The actor builder follows the shipped rod builder, handling its seam only once
when initializing a closed loop's translation degrees of freedom.
"""
from dataclasses import dataclass
import numpy as np
from robosimstudio.specs.physics import HostActor
from robosimstudio.scene.registry import register_entity
from robosimstudio.engines.geometry import actor_geometry, register_actor_kind, register_actor_builder
from robosimstudio_materials.rod.spec import RodSpec
from robosimstudio_materials.rod.superdex import EntityRodSuperdex
from robosimstudio_materials.rod.actor import read_rod, transported_frames, anchor_dofs, teleport_rod, CONSUMES
from typing import Any

@dataclass(frozen=True,kw_only=True)
class ElasticLoopSpec(RodSpec):
    entity: str = 'elastic_loop'
    rest_scale: float = .97

class ElasticLoopEntity(EntityRodSuperdex):
    def host_actor(self):
        base=super().host_actor()
        ring=self.nodes()[:-1]
        centre=ring.mean(axis=0)
        natural=centre+(ring-centre)*self.spec.rest_scale
        return HostActor(kind='elastic_loop',params={**base.params,'stress_free':natural.tolist()})

register_entity('elastic_loop')(ElasticLoopEntity)
register_entity('elastic_loop',engine='superdex')(ElasticLoopEntity)
register_actor_kind('elastic_loop',read_rod,summary='A closed elastic rod with a smaller natural circumference.')

def build_elastic_loop(
    bridge: Any, record: dict, particle_q: np.ndarray = None, tet_indices=None, tet_materials=None
) -> dict:
    """A cable as a SuperDex Cosserat rod.

    Consecutive nodes form one polyline element each
    (``create_mesh_shape(nodes_per_element=2, ...)``). Unlike a soft or shell
    actor:

    * **Four degrees of freedom per node**: a twist about the tangent beside
      the translation. The read-back slices the first three.
    * **Not readable by ``NodePositions``** (SuperDex supports it "for soft and
      shell actors" only). The configuration is the rest mesh plus a per-node
      displacement, so this actor carries its own reader.

    Stiffnesses are axial, flexural and torsional, plus a linear density.
    """
    physics = bridge.physics
    del particle_q, tet_indices, tet_materials  # the shared reader takes them off the model
    geom = actor_geometry(bridge.model, {**record, "kind": "rod"})
    start, count, params, rest = geom.start, geom.count, geom.params, geom.rest
    closed = bool(params.get("closed", False))
    # A closed rod's last particle is its seam, node 0 drawn twice
    # (EntityRodSuperdex.nodes): the engine builds the loop from the others.
    ring = rest[:-1] if closed else rest
    # ``rest`` is where the nodes start; the actor is built at its stress-free
    # shape, which is the same polyline unless the entity states another.
    free = np.asarray(params["stress_free"], dtype=np.float64) if "stress_free" in params else ring

    radius = float(params.get("radius", 0.005))
    if closed and len(ring) < 3:
        raise ValueError(f"rod {record.get('name')!r}: a closed loop needs at least 3 nodes, got {len(ring)}")
    if bool(params.get("skin", True)):
        # Contact on a tubular skin embedded on the polyline (as the engine's
        # tendon example builds a rod). Centerline samples alone let the axis
        # rest on the surface: +0.91 mm clearance for an 11 mm cable that
        # should show +11.0. The simulation mesh is still the polyline, so the
        # read-back is unchanged.
        # A loop has one element per node, the last running back to node 0, and
        # one frame axis per element: transported round the closed polyline.
        axes = transported_frames(np.vstack([free, free[:1]]) if closed else free)
        np_real = np.float64 if physics.uses_double_precision() else np.float32
        model = physics.experimental.generate_tubular_rod_model_data(
            nodes=free.astype(np_real),
            element_frame_axes=axes.astype(np_real),
            radius=radius,
            num_cross_section_segments=int(params.get("skin_segments", 8)),
            is_closed_loop=closed,
        )
        shape = physics.create_model_shape(model)
    else:
        nodes = len(ring)
        segments = np.stack([np.arange(nodes), (np.arange(nodes) + 1) % nodes], axis=1).astype(np.int32)
        segments = segments if closed else segments[:-1]
        shape = physics.create_mesh_shape(
            nodes_per_element=2,
            coordinates=free.ravel().astype(np.float64),
            connectivity=segments.ravel(),
        )
    material = physics.experimental.RodMaterialParams()
    material.axial_stiffness = float(params.get("axial_stiffness", 1.0e5))
    flexural = params.get("flexural_stiffness", 2.0e-2)
    material.flexural_stiffness = (
        [float(v) for v in flexural] if isinstance(flexural, (list, tuple)) else [float(flexural)] * 2
    )
    material.torsional_stiffness = float(params.get("torsional_stiffness", 1.0e-2))
    # Linear density [kg/m]; EntityRodSuperdex.host_actor derives it from
    # density x cross-section.
    material.linear_density = float(params.get("linear_density", 0.19))
    # Rotational inertia per length [kg*m] -- rho * J for a circular section.
    # Left at the engine's zero, a node's twist has no mass behind it.
    inertia = params.get("linear_rotational_inertia")
    if inertia is None:
        inertia = 0.5 * material.linear_density * radius**2
    material.linear_rotational_inertia = float(inertia)
    material.mass_damping_coefficient = float(params.get("mass_damping", 0.0))
    material.stiffness_damping_coefficient = float(params.get("stiffness_damping", 1.0e-3))

    rod_params = physics.experimental.RodActorParams()
    rod_params.name = str(record.get("name", f"rod:{start}"))
    rod_params.shape = shape
    rod_params.material = material
    # Rest coordinates are already world, so at one world the root is the
    # identity. Replicated, the root carries this world's placement; see the
    # bridge's ``actor_root``.
    rod_params.world_from_local = bridge.actor_root(record)
    rod_params.has_gravity = True
    rod_params.layer = "soft"
    rod_params.collider_type = physics.ColliderType.POINT_CLOUD
    rod_params.point_cloud_collider.radius = radius
    rod_params.point_cloud_collider.self_contact = bool(params.get("self_contact", False))
    rod_params.use_visual_mesh_contact = bool(params.get("skin", True))
    samples = params.get("skin_samples")
    if samples:
        # Quadrature points per skin triangle. A skin of 8 sides on 5 mm
        # elements samples every ~2.4 mm round and 5 mm along: a polymer
        # clip's 1.3 mm lip slipped between those samples and sat 1.4 mm
        # inside the cable (measured), where every sample was outside it.
        rod_params.visual_mesh_contact_element_type = getattr(physics.ActorBoundaryElementType, str(samples))
    rod_params.contact = bridge.contact_params(params, penalty=8.0e7, friction=0.9, padding=2.0e-3)
    actor = physics.experimental.create_rod_actor(bridge.scene_of(record.get("world", 0)), rod_params)

    reference = np.asarray(actor.get_mesh().coordinates, dtype=np.float64).reshape(-1, 3)
    stride = max(1, len(np.asarray(actor.get_displacements())) // max(1, len(reference)))
    if free is not ring:
        teleport_rod(bridge, record, actor, ring, stride)

    anchors = np.asarray(params.get("anchors", ()), dtype=np.int64)
    twists = np.asarray(params.get("anchor_twists", ()), dtype=np.int64)
    if anchors.size or twists.size:
        dofs, values = anchor_dofs(anchors, rest, stride, twists)
        actor.add_boundary_condition_dofs_world_permanent(dof_indices=dofs, dof_values_world=values)

    def read_nodes() -> np.ndarray:
        """Rest plus the translation half of each node's degrees of freedom; a loop's seam after them."""
        nodes = reference + np.asarray(actor.get_displacements()).reshape(-1, stride)[:, :3]
        return np.vstack([nodes, nodes[:1]]) if closed else nodes

    np_real = np.float64 if physics.uses_double_precision() else np.float32
    return {
        "name": str(record.get("name", "")),
        "actor": actor,
        "read": read_nodes,
        "start": start,
        "count": count,
        "nodes": len(reference),
        "prev": rest.astype(np_real).copy(),
    }


register_actor_builder('superdex','elastic_loop',build_elastic_loop,consumes=CONSUMES,summary='Closed rod initialized at elastic strain, then released.')

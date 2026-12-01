"""Sixteen dynamic paper hang tags on a carton-covered packing bench.

Initial meshes/centerlines were relaxed together under gravity. This file only
builds their initial state; no object motion, robot routine, pins or grasp latch.
"""
from dataclasses import replace
from pathlib import Path
import json

import robosimstudio as rss
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB
from robosimstudio.scene.registry import register_entity
from robosimstudio_materials.paper import CARDBOARD
from robosimstudio_materials.rod.entity import EntityRod


@register_entity('tag_string')
class TagString(EntityRod):
    """Ordinary flexible rod, using the robot's existing finger geometry."""
    def _decompose_working_tips(self, builder):
        self._tip_colors = {}


TAG_SIZE = (.095, .055)
TAG_NAMES = [f'tag_{i:02d}' for i in range(1, 17)]
STRING_NAMES = [f'string_{i:02d}' for i in range(1, 17)]
BUNDLE_NAMES = [f'bound_bundle_{i:02d}' for i in range(1, 13)]
STRING_REST = json.loads(Path('assets/string_rest.json').read_text())
BUNDLE_REST = json.loads(Path('assets/bundle_rest.json').read_text())

physics = replace(rss.GENERIC, substeps=8,
    collision=rss.CollisionSpec(full_surface_contact=True))
physics = physics.with_backend('*', rss.backend('vbd', iterations=5,
    particle_self_contact_radius=.0005, particle_self_contact_margin=.0005,
    rigid_body_contact_buffer_size=256))
scene = rss.Scene(cell='bench_075', name='hang_tag_sorting', physics=physics,
    render=replace(LAB, scenery='', key_intensity=1.25, ambient=(.85,.85,.85)))
scene.add(rss.CameraSpec(name='ego', width=1920, height=1080, fov_y=48,
    eye=(.32,.02,1.18), look_at=(.65,.02,.755)))
scene.add(rss.CameraSpec(name='side', width=1280, height=720, fov_y=48,
    eye=(.68,.95,1.05), look_at=(.64,0,.77)))
scene.add(rss.robot('yam_bimanual'))
scene.add(rss.slab(name='carton_work_surface', half=(.292,.385,.003), at=(0,0,.003),
    color=(1,1,1), friction=.5, finish=Finish(roughness=.52,
        texture='assets/carton_surface.png', uv_scale=(1/.584,1/.77))))

# 500 gsm card stock, with the slight initial warpage of the relaxed surface.
# All particles retain positive mass; pinned is explicitly empty.
card = replace(CARDBOARD, thickness=.0006, particle_radius=.0003,
    edge_ke=80, edge_kd=.02, tri_kd=.03, friction=.45, contact_kd=.1,
    zero_rest_angle=False)
for name in TAG_NAMES:
    scene.add(rss.paper(name=name, size=TAG_SIZE, mesh='mesh',
        asset=rss.AssetSpec(path=str(Path(f'assets/{name}_rest.obj').resolve())),
        at=(0,0,0), material=card, pinned='', color=(.94,.945,.93),
        settle_frames=60, settle_substeps=8,
        finish=Finish(roughness=.88, texture='assets/tag_face.png',
            uv_scale=(1/TAG_SIZE[0],1/TAG_SIZE[1]))))

# Tabletop adaptation of the stack held in the person's left hand.
scene.add(rss.box(name='receiving_stack', half=(.0475,.0275,.003), at=(-.08,0,.009),
    mass=.025, color=(.94,.94,.92), friction=.6,
    finish=Finish(roughness=.9, texture='assets/tag_face.png',
        uv_scale=(1/.095,1/.055))))

# Separate free cords: the physical knot fastening to each card is not modeled.
for name in STRING_NAMES:
    scene.add(rss.rod(name=name, entity='tag_string',
        nodes=tuple(map(tuple, STRING_REST[name])), radius=.0004, density=700,
        stretch_ke=2000, stretch_kd=.02, bend_ke=1.e-8, bend_kd=1.e-5,
        contact_ke=1000, contact_kd=.05, contact_gap=.0001,
        mu_base=.6, mu_cable=.6, mu_gripper=1, mu_surface=.6,
        surface_labels=('carton_work_surface',), color=(.91,.90,.83),
        allow_grasp_latch=False, filter_fingertip_scenery=False, anchors=()))

# The side cartons clear the YAM shoulders by shortening their near ends.
film = rss.ClothMaterialSpec(edge_ke=.02, edge_kd=.02, areal_density=.12,
    particle_radius=.001, friction=.6, contact_kd=.1)
for side in (-1,1):
    label = 'left' if side == 1 else 'right'
    h = .12 if side == 1 else .09
    scene.add(rss.slab(name=f'{label}_packing_carton', half=(.28,.065,h),
        at=(.02,side*.405,.006+h), color=(.80,.805,.78), friction=.5))
    scene.add(rss.sheet(name=f'{label}_packing_sheet', size=(.54,.12), cells=(18,8),
        at=(-.25,side*.405-.06,.009+2*h), material=film, color=(.85,.855,.83),
        settle_frames=60, settle_substeps=8, finish=Finish(roughness=.6)))

# Bound inventory stacks are free rigid aggregate bodies.
for name in BUNDLE_NAMES:
    pose = BUNDLE_REST[name]
    scene.add(rss.box(name=name, half=(.0475,.0275,.007),
        at=tuple(pose[:3]), quat=tuple(pose[3:]), mass=.08,
        friction=.55, color=(.95,.95,.93),
        finish=Finish(roughness=.84, texture='assets/bundle_face.png',
            uv_scale=(1/.095,1/.055), uv_offset=(.5,.5))))
scene.add(rss.slab(name='back_carton_wall', half=(.005,.335,.105), at=(.302,0,.111),
    color=(1,1,1), finish=Finish(roughness=.58, texture='assets/carton_print.png',
        uv_scale=(1/.67,1/.21), uv_offset=(.5,0))))

"""Yellow plastic connector assembly bench. No action routine, all handled parts free."""
from pathlib import Path
from dataclasses import replace
import math
import json
import numpy as np
import robosimstudio as rss
from robosimstudio.specs import AssetSpec, CellSpec, backend, CollisionSpec
from robosimstudio.scene.registry import register_cell
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio.domains.rigid.entity import EntityRigid

ROOT=Path(__file__).parent
A=ROOT/'assets'
# Settled placements are measurements of free-body settling, not motion scripts.
SETTLED=json.loads((A/'settled_parts.json').read_text())
# Phone scale: 75 x 160 mm; 750 mm worktop is an assumption.
register_cell(CellSpec(name='connector_bench',surface_z=.75,center=(0,0,0),half=(.53,.30,.02)))
physics=replace(rss.MUJOCO_500HZ.with_backend('cloth',backend('vbd',rigid_body_contact_buffer_size=1024,rigid_body_particle_contact_buffer_size=16384)).with_backend('*',backend('mujoco',substeps=2,use_mujoco_cpu=True,use_mujoco_contacts=True,nconmax=8192,njmax=32768,iterations=80,enable_multiccd=True)), use_cuda_graph=False,coupling=rss.coupler('one_way'), collision=CollisionSpec(contact_ke=6e4,contact_kd=300,rigid_gap=.0002))
scene=rss.Scene(cell='connector_bench',physics=physics,name='yellow_connector_assembly',render=replace(LAB,scenery='',key_intensity=1.9,ambient=(1.2,1.2,1.2),quality='preview'))
YELLOW=(.84,.65,.001)
plastic=Finish(roughness=.29)
metal=Finish(roughness=.29,metallic=.85)
wood=Finish(roughness=.48,texture=str(A/'red_plywood_v2.png'),uv_scale=(1.7,1.7))
cloth_finish=Finish(roughness=.91,texture=str(A/'floral_print_v3.png'),uv_scale=(.96,1.71))

def quat(rx=0,ry=0,rz=0):
    from scipy.spatial.transform import Rotation
    return tuple(Rotation.from_euler('xyz',[rx,ry,rz]).as_quat())

@rss.register_entity("inventory_rigid")
class InventoryRigid(EntityRigid):
    """Ordinary free rigids with contact rolling resistance for ribbed plastic."""

    def build(self, builder, episode):
        first_shape = builder.shape_count
        super().build(builder, episode)
        for shape in range(first_shape, builder.shape_count):
            builder.shape_material_mu_rolling[shape] = 0.001  # assumed resistance from the ribs
            dimensions = builder.custom_attributes['mujoco:condim']
            if dimensions.values is None: dimensions.values = {}
            dimensions.values[shape] = 6


def mesh(name,asset,at,q=(0,0,0,1),color=YELLOW,mass=.018,static=False,proxy=True,finish=plastic):
    if name in SETTLED:
        at=SETTLED[name]['at'];q=SETTLED[name]['quat']
    paths=tuple(str(p) for p in sorted(A.glob(asset+'_collision_*.obj'))) if proxy else ()
    scale=1.2 if asset in ['threaded_connector','threaded_collar','connector_body_detail','spare_barrel','collar','straight_union_v3','elbow_union','oring'] else 1.0
    if asset in ['connector_body_detail','threaded_connector']: color=None
    inventory=asset in ['collar','spare_barrel','connector_body']
    if inventory: paths=()
    spec=AssetSpec(path=str(A/(asset+'.obj')),collision_paths=paths,scale=scale,material_colors=asset in ['connector_body_detail','threaded_connector'],approximate='convex_hull' if inventory else None)
    return scene.add(rss.body(name=name,entity='inventory_rigid' if inventory else 'rigid',asset=spec,at=at,quat=q,color=color,mass=mass,static=static,friction=.6,contact_gap=.00015,ke=1e5,kd=100,finish=finish))

# Main pair: free male/female helical surfaces, 2.4 mm pitch after scaling.
# Stored poses initialize the scene only; no routine or pose animation is bound.
# The held parts are lowered onto the worktop because the person is omitted.
connector_body=mesh('connector_body','threaded_connector',(-0.010289,-0.076439,0.014),quat(0,math.pi/2,0))
screw_collar=mesh('screw_collar','threaded_collar',(0.024873,-0.074885,0.014),quat(0,math.pi/2,0),mass=.006)
completed_union=mesh('completed_union','straight_union_v3',(-0.053446,0.045897,0.013),quat(0,math.pi/2,-.26))
elbow_front=mesh('elbow_front','elbow_union',(-0.036223,-0.131630,0.0136),quat(rz=2.1),mass=.025,proxy=False)
elbow_rear=mesh('elbow_rear','elbow_union',(-0.037898,-0.033226,0.0136),quat(rz=2.0),mass=.025,proxy=False)
loose_seal=mesh('loose_seal','oring',(0.076795,-0.007912,0.0016),color=(.018,.016,.019),mass=.0003,finish=Finish(roughness=.8))

# White parts tray with five separate wall/floor collision proxies on one body.
tx,ty=.347,.006
theta=.10
c,s=math.cos(theta),math.sin(theta)
def traypos(x,y,z):return (tx+c*x-s*y,ty+s*x+c*y,z)
def slab(name,half,at,color,finish=None,q=None,collide=True):
    return scene.add(rss.slab(name=name,half=half,at=(*at,*(q or (0,0,0,1))),color=color,finish=finish,collide=collide))
mesh('parts_tray','parts_tray_final',(tx,ty,.0012),quat(rz=theta),color=(.96,.93,.84),mass=.075,static=False,finish=Finish(roughness=.9))
# The 77 spare mouldings remain free. Convex inventory hulls close their bores;
# the main threaded pair retains its open bores and explicit thread surfaces.
rng=np.random.default_rng(73)
for j in range(8):
    for i in range(6):
        x=-.0825+i*.033+rng.uniform(-.001,.001);y=-.098+j*.028
        mesh(f'spare_collar_{j*6+i:02d}','collar',traypos(x,y,.0102),quat(rz=rng.uniform(-3,3)),mass=.006)
        if (i+j)%3==1:
            mesh(f'spare_top_{j*6+i:02d}','collar',traypos(x+rng.uniform(-.003,.003),y+rng.uniform(-.003,.003),.034),quat(rng.uniform(-.9,.9),rng.uniform(-.9,.9),rng.uniform(-3,3)),mass=.006)
for j,(x,y) in enumerate([(-.065,-.070),(.060,-.040),(-.052,.002),(.061,.039),(-.062,.073)]):
    mesh(f'spare_sleeve_{j}','connector_body',traypos(x,y,.090),quat(rng.uniform(.5,1.8),rng.uniform(.7,1.8),rng.uniform(-3,3)),mass=.015)
for j,(x,y) in enumerate([(-.07,-.095),(-.01,-.079),(.06,-.086),(-.07,-.025),(.01,-.015),(.06,.010),(-.060,.055),(.012,.080)]):
    mesh(f'spare_barrel_{j}','spare_barrel',traypos(x,y,.150),quat(rng.uniform(.5,1.9),rng.uniform(.5,1.9),rng.uniform(-3,3)),mass=.01)

# Left translucent tub of stationary metal threaded fittings.
mesh('metal_tub','metal_tub_final',(-0.245610,0.065273,.0007),quat(rz=-.08),color=(.80,.78,.79),static=True,proxy=False,finish=Finish(roughness=.22,opacity=.32))
scene.add(rss.StaticSpec(name='metal_fittings',asset=AssetSpec(path=str(A/'metal_fittings_final.obj')),xform=(-0.245610,0.065273,.7511,0,0,-.039989,.9992),world_xform=True,color=(.61,.62,.48),finish=metal,collide=False))
# Upright vacuum flask behind the tray in the rear-right corner.
mesh('vacuum_flask','flask_wide',(.49017,.17634,.0007),color=(.68,.56,.25),static=True,proxy=False,finish=Finish(roughness=.3,metallic=.65))
mesh('flask_seam','flask_band_wide',(.49017,.17634,.1422),color=(.19,.055,.19),static=True,proxy=False,finish=Finish(roughness=.3,metallic=.7))

# Dark glass phone and the narrow metallic/case rim as one free rigid phone.
phone=scene.add(rss.body(name='phone',asset=AssetSpec(path=str(A/'phone.obj'),material_colors=True,approximate='bounding_box'),at=tuple(SETTLED['phone']['at']),quat=tuple(SETTLED['phone']['quat']),mass=.18,friction=.5,finish=Finish(roughness=.25)))

# Work surface and supporting frame, red plywood partitions and yellow edge band.
bench_q=quat(rz=.0165)
slab('worktop',(.53,.30,.015),(.12,-.084,-.015),(1,1,1),wood,bench_q)
for i,(x,y) in enumerate([(-.34,-.32),(.58,-.32),(-.34,.15),(.58,.15)]):
    slab(f'table_leg_{i}',(.023,.023,.356),(x,y,-.386),(1,1,1),wood)
# Rear wall follows the diagonal baseline measured in the reference.
slab('rear_partition',(.535,.005,.145),(.12,.213,.145),(1,1,1),wood,bench_q)
slab('rear_yellow_edge',(.535,.0055,.0015),(.12,.213,.2915),(.91,.67,.035),Finish(roughness=.5),bench_q)
slab('left_partition',(.005,.30,.145),(-.411,-.077,.145),(1,1,1),wood,bench_q)
slab('right_partition',(.005,.30,.145),(.650,-.068,.145),(1,1,1),wood,bench_q)
slab('right_pale_edge',(.0054,.30,.0012),(.650,-.068,.2915),(.82,.76,.61),Finish(roughness=.8),bench_q)

# A real membrane cloth covering, resting on the worktop, and a woven black strap.
clothmat=ClothMaterialSpec(tri_ke=1e4,tri_ka=1e4,edge_ke=.025,areal_density=.22,particle_radius=.0007,friction=.45,contact_ke=1e4,contact_kd=10)
scene.add(rss.sheet(name='floral_tablecloth',size=(1.04,.575),cells=(40,26),at=(-.395145,-.38254,.0016),quat=bench_q,material=clothmat,color=(1,1,1),finish=cloth_finish,settle_frames=12))
scene.add(rss.ClothSpec(name='black_strap',mesh='mesh',asset=AssetSpec(path=str(A/'strap_v3.obj')),pose=(0,0,0),material=replace(clothmat,edge_ke=.07,areal_density=.45),color=(.009,.009,.012),finish=Finish(roughness=.95),settle_frames=25))
scene.add(rss.sheet(name='strap_tail',size=(.014,.055),cells=(2,8),at=(-.341,.005,.004),material=clothmat,color=(.009,.009,.012),quat=quat(rz=.35),settle_frames=12))

# The person is replaced by the requested YAM, mounted on two clear pedestals
# beyond the near table edge; its neutral arms leave the worktop unobstructed.
scene.add(rss.robot('yam_bimanual',at=(0,-.65,.0006,0,0,.70710678,.70710678)))
for name,x in [('left',-.31),('right',.31)]:
    slab('robot_pedestal_'+name,(.085,.08,.371),(x,-.65,-.371),(.13,.14,.15),Finish(roughness=.6))

# Far workshop: pale tiled floor, another bench, red seats and shutter.
slab('room_floor',(2.8,2.8,.004),(0,0,-.746),(.74,.72,.65),Finish(roughness=.4))
slab('opposite_bench',(.62,.20,.018),(.10,.69,-.005),(1,1,1),wood)
for i,(x,y) in enumerate([(-.43,.53),(.63,.53),(-.43,.85),(.63,.85)]):
    slab(f'opposite_bench_leg_{i}',(.022,.022,.3595),(x,y,-.3825),(1,1,1),wood)
for i,x in enumerate([-.40,.14,.65]):
    slab(f'red_stool_seat_{i}',(.12,.12,.018),(x,.91,-.33),(.70,.025,.018),Finish(roughness=.35))
    for j,(dx,dy) in enumerate([(-.085,-.085),(.085,-.085),(-.085,.085),(.085,.085)]):
        slab(f'stool_{i}_leg_{j}',(.018,.018,.197),(x+dx,.91+dy,-.545),(.70,.025,.018),Finish(roughness=.35))
slab('distant_shutter',(.018,.95,.52),(-1.15,.70,-.15),(.14,.15,.14),Finish(roughness=.65))
for i in range(14):slab(f'shutter_slat_{i}',(.006,.95,.005),(-1.125,.70,-.66+i*.075),(.21,.21,.20),Finish(roughness=.55))

# Room shell and the visible blue storage box behind the opposite workbench.
slab('far_wall',(1.9,.025,1.25),(.25,1.65,.508),(.80,.79,.74),Finish(roughness=.9))
slab('blue_storage_box',(.07,.09,.105),(-.13,.69,.118),(.025,.23,.49),Finish(roughness=.45))
slab('storage_box_handle',(.026,.001,.008),(-.13,.599,.133),(.008,.015,.023),Finish(roughness=.7),collide=False)
slab('storage_box_lid',(.071,.091,.004),(-.13,.69,.227),(.04,.28,.55),Finish(roughness=.4))

scene.add(rss.CameraSpec(name='reference',width=1920,height=1080,fov_y=68.87129565602308,eye=(-0.05643040628140747, -0.217319355953641, 1.2030538678540408),look_at=(0.12956084925572675, 0.3972209961235977, 0.4364070074727411),up=(-0.20564329759710032, 0.7873275755493702, 0.5812281160894931)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=50,eye=(1.25,-1.25,1.7),look_at=(.08,-.18,.75)))

# Evaluation region to the right of the first completed coupling; frame is the work surface.
scene.add(rss.RegionSpec(name="finished_area",frame="",xy_ranges=(-.025,.020,.090,.130),z_range=(.004,.045)))

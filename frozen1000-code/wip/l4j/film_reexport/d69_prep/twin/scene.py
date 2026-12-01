"""Six-set eraser packing station. Dimensions in metres; no task motion is scripted."""
from dataclasses import replace
from pathlib import Path
import math
import robosimstudio as rss
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB

ASSETS=Path(__file__).parent/'assets'
def yaw(a): return (0,0,math.sin(a/2),math.cos(a/2))
Z=.75
FILM=ClothMaterialSpec(shell='membrane',thickness=.00008,areal_density=.074,
    shell_young=2.0e8,shell_poisson=.4,particle_radius=.0011,
    friction=.35,tri_ke=6000,tri_ka=24000,edge_ke=.000009,edge_kd=.0001)
COVER=ClothMaterialSpec(shell='membrane',thickness=.00045,areal_density=.09,
    shell_young=2e6,shell_poisson=.3,particle_radius=.0012,friction=.55,
    tri_ke=1500,tri_ka=2000,edge_ke=.00008)
scene=rss.Scene(cell='void',name='six_eraser_sets',physics=rss.BAG_60HZ.with_backend('bag',rss.backend('superdex',substeps=2,feedback_dv_max=.1)),
    render=replace(LAB,scenery='',key_intensity=1.25,ambient=(.85,.85,.85)))
scene.add(rss.CameraSpec(name='ego',width=1280,height=720,fov_y=62,
        eye=(0,-.45,1.22),look_at=(0,.055,.78)))
scene.add(rss.robot('yam_bimanual',at=(0,-.48,Z,*yaw(math.pi/2))))
scene.add(rss.slab(name='worktable',half=(.62,.43,.025),at=(0,-.015,Z-.025),color=(.63,.72,.73)))
scene.add(rss.sheet(name='blue_table_cover',size=(1.22,.84),cells=(48,32),
    at=(-.61,-.435,Z+.0013),material=COVER,color=(.32,.57,.65),settle_frames=0))
FREE=[]
# Six target pouches: one under the hands, five on the left supply pile.
POUCH_POS=[(-.03,-.12,0,0),(-.35,.03,0,-.10),(-.40,-.015,.004,.12),
           (-.32,.07,.008,-.22),(-.40,.04,.012,.20),(-.33,-.02,.016,-.06)]
for i,(x,y,z,a) in enumerate(POUCH_POS):
    name=f'pouch_{i+1:02d}'
    scene.add(rss.bag(name=name,size=(.175,.105),cells=(18,10),at=(x,y,Z+.004+z),
        quat=yaw(a),lip=.01,lip_angle=0,material=FILM,color=(.88,.59,.69),
        finish=Finish(roughness=.28,texture=str(ASSETS/'pouch_print.png'),uv_scale=(1/.185,1/.105)),
        settle_frames=0,mass_damping=2.0))
    scene.add(rss.seal(f'seal_{i+1:02d}',name,state='open',break_force=1.5,points=3))
    FREE.append(name)
# The rounded holders keep their genuine clip profile, with a slab collider per barrel band.
PEN_POS=[(-.13,.19,-1.2),(-.102,.19,-1.18),(-.074,.19,-1.2),(-.044,.16,-1.25),
         (.06,.13,-.7),(.105,.08,-.8),(.13,.20,-1.45),(.18,.12,-1.5),
         (.14,.015,.1),(.02,-.30,-1.5),(.08,-.24,-1.55),(-.19,.21,-1.22)]
for i,(x,y,a) in enumerate(PEN_POS):
    name=f'holder_{i+1:02d}'
    scene.add(rss.body(name=name,asset=rss.AssetSpec(path=str(ASSETS/'holder.obj'),material_colors=True),
        collider='slabs',at=(x,y,Z+.0091),quat=yaw(a),mass=.012,friction=.45))
    FREE.append(name)
for i,(x,y,a) in enumerate([(-.015,.24,-.2),(.005,.22,-.2),(.09,.06,-.7),(.19,.01,-1.5),(.16,-.04,-1.45),(.12,-.23,-1.55),(-.012,.125,-1.5),(.035,.245,-.5),(.18,.22,-1.4),(.195,-.12,-1.5),(-.02,-.29,-1.5),(.11,.265,-.4)]):
    name=f'refill_{i+1:02d}'
    scene.add(rss.box(name=name,half=(.044,.0023,.0023),at=(x,y,Z+.0047),quat=yaw(a),
        mass=.003,color=(.86,.56,.65),friction=.45))
    FREE.append(name)
# Open white tray: separate fixed slabs make its cavity real.
scene.add(rss.slab(name='white_bin',half=(.137,.205,.004),at=(.385,.025,Z+.004),color=(.88,.89,.80)))
for n,h,p in [('left',(.004,.205,.048),(.244,.025,Z+.048)),('right',(.004,.205,.048),(.526,.025,Z+.048)),
              ('back',(.137,.004,.048),(.385,.234,Z+.048)),('front',(.137,.004,.048),(.385,-.184,Z+.048))]:
    scene.add(rss.slab(name='bin_'+n,half=h,at=p,color=(.9,.91,.83)))
# One shared settle instead of one full scene settle per bag.
scene.add(rss.bag(name='spare_pouch_01',size=(.175,.105),cells=(18,10),at=(-.46,-.14,Z+.004),
    quat=yaw(-.3),lip=.01,lip_angle=0,material=FILM,color=(.88,.59,.69),
    finish=Finish(roughness=.28,texture=str(ASSETS/'pouch_print.png'),uv_scale=(1/.185,1/.105)),
    settle_frames=0,mass_damping=2.0))
FREE.append('spare_pouch_01')

# The rear room, visible in the clip, is actual geometry.
scene.add(rss.slab(name='rear_wall',half=(.8,.015,.48),at=(0,.46,1.20),color=(.62,.64,.57)))
scene.add(rss.slab(name='wall_left_panel',half=(.14,.018,.48),at=(-.48,.43,1.20),color=(.54,.58,.54)))
scene.add(rss.slab(name='wall_right_post',half=(.055,.02,.48),at=(.51,.43,1.20),color=(.75,.74,.64)))
scene.add(rss.slab(name='robot_mount',half=(.42,.075,.025),at=(0,-.52,Z-.025),color=(.45,.47,.45)))
# Nonwoven wall sheet is suspended by its real top edge.
scene.add(rss.box(name='cover_rail',half=(.37,.006,.006),at=(.02,.417,1.36),static=True,color=(.6,.7,.72)))
scene.add(rss.sheet(name='blue_wall_cover',size=(.74,.60),cells=(30,24),at=(-.35,.415,.76),
    quat=(.70710678,0,0,.70710678),material=COVER,color=(.25,.64,.74),
    held_by='cover_rail',particle_sets=(('held',lambda p:(p[:,2]>1.35)|(p[:,2]<.77)|(p[:,0]<-.34)|(p[:,0]>.38)),),settle_frames=0))

# Additional empty supply bags, staggered as a heap rather than one box.
for i in range(2,10):
    level=(i-2)//3
    x,y=[(-.47,-.10),(-.43,.12),(-.29,.17)][(i-2)%3]
    name=f'spare_pouch_{i:02d}'
    scene.add(rss.bag(name=name,size=(.175,.105),cells=(18,10),
        at=(x,y,Z+.009+level*.005),quat=yaw([-.32,.21,-.55][i%3]),lip=.01,lip_angle=0,
        material=FILM,color=(.88,.59,.69),finish=Finish(roughness=.28,texture=str(ASSETS/'pouch_print.png'),uv_scale=(1/.185,1/.105)),settle_frames=0))
    FREE.append(name)
# Existing packs in the receiving bin, laid as overlapping rows.
for i in range(6):
    name=f'existing_pack_{i+1:02d}'
    scene.add(rss.bag(name=name,size=(.175,.105),cells=(18,10),
        at=(.38+(.012 if i%2 else -.012),-.06+.15*(i%2),Z+.012+.004*(i//2)),
        quat=yaw(math.pi/2+(.10 if i%2 else -.10)),lip=.01,lip_angle=0,material=FILM,
        color=(.88,.59,.69),finish=Finish(roughness=.28,texture=str(ASSETS/'pouch_print.png'),uv_scale=(1/.185,1/.105)),settle_frames=0))
    FREE.append(name)
# Long retail cartons beyond the tray at the right edge.
# Keep both columns on the bench and span two cloth vertex rows beneath
# each base: 20/18 mm inward leaves 8 mm at the outer table edge and
# 2 mm beside the bin. Seat the bottom above the cloth's contact radius.
for i in range(12):
    name=f'carton_{i+1:02d}'
    scene.add(rss.box(name=name,half=(.018,.12,.008),at=(.550+.044*(i%2),.17,Z+.0106+.016*(i//2)),
        mass=.03,color=(.84,.86,.83),friction=.5))
    FREE.append(name)
scene.add(rss.sheet(name='folded_white_paper',size=(.15,.045),cells=(12,4),
    at=(-.57,.32,Z+.0035),material=ClothMaterialSpec(shell='membrane',thickness=.00015,
    areal_density=.09,shell_young=2e9,shell_poisson=.3,particle_radius=.0011,
    tri_ke=10000,tri_ka=10000,edge_ke=.001),color=(.89,.89,.83),settle_frames=150))
FREE += ['blue_table_cover','blue_wall_cover','folded_white_paper']

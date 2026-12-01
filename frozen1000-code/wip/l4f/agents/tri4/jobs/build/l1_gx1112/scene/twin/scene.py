"""Floor packing station: contact-testable carton sealing and two flexible hardware bags."""
from dataclasses import replace
from pathlib import Path
import math
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.cloth import ClothMaterialSpec
import pouch

A = Path(__file__).parent / 'assets'
CARD = (.53,.37,.22)
kraft = Finish(roughness=.86, texture=str(A/'kraft.png'), uv_scale=(3,3))
film = Finish(roughness=.23, opacity=.65)
scene = rss.Scene(cell='void', physics=rss.SEAL_500HZ.with_backend("*", rss.backend("mujoco", nconmax=2048, njmax=4096, enable_multiccd=True)), name='egoinfinity__GX011112_7a6367ded0f4', render=replace(LAB, scenery='', key_intensity=1.2, ambient=(.9,.9,.9)))
scene.add(rss.robot('yam_bimanual', at=(0,-.63,0,0,0,.70710678,.70710678)))
scene.add(rss.slab(name='concrete_floor',half=(2.8,2.8,.035),at=(0,0,-.035), color=(.7,.7,.7),finish=Finish(roughness=.83,texture=str(A/'concrete.png'),uv_scale=(2,2))))

hinges=tuple(rss.JointSpec(name=f'{e}_{s}_hinge', q=0, damping=.02, friction=.035, target_ke=0,target_kd=0) for e in ['bottom','top'] for s in ['near','far','left','right'])
scene.add(rss.articulated(name='shipping_box',asset=str(A/'carton.usda'),at=(0,0,.1425),fixed_base=False,joints=hinges,self_collide=True,finish=kraft))
scene.add(rss.body(name='tape_dispenser',asset=str(A/'dispenser.usda'),at=(.32,-.005,.001),mass=.19,friction=.65))

# Pre-cut strips stand in for dispensing and cutting. A real sheet is bonded onto each
# very thin free backing; two breakable contact joints bridge the two carton flaps.
tape_mat=ClothMaterialSpec(shell='membrane',thickness=.0001,areal_density=.09,shell_young=2e6,shell_poisson=.3,particle_radius=.001,friction=.6)
for end,y in [('bottom',-.20),('top',-.28)]:
    backing=f'{end}_tape_backing'; sheet=f'{end}_packing_tape'
    scene.add(rss.box(name=backing,half=(.21,.024,.0006),at=(.29,y,.0007),mass=.006,friction=.65,color=(.64,.47,.22),finish=film))
    scene.add(rss.sheet(name=sheet,size=(.42,.048),cells=(28,4),at=(.08,y-.024,.0023),material=tape_mat,color=(.78,.65,.36),finish=film,settle_frames=0))
    scene.add(rss.stick(f'{end}_tape_laminate',sheet,on=backing,break_force=.08,reach=.004))
    # Each target is in its own flap's local body frame. Both must meet to close the seam.
    for side,dy in [('near',.060),('far',-.060)]:
        dz=.0027 if end=='bottom' else -.0027
        # tri4 2026-11-15: the backing goes on with its laminated sheet facing OUT on both seams. The top flaps' +z points into
        # the carton, so the top backing is mated turned 180 deg about x (was identity: its sheet sat 0.85 mm inside the top flap).
        q=(0,0,0,1) if end=='bottom' else (1,0,0,0)
        scene.add(rss.snap(f'{end}_adhesion_{side}',f'shipping_box/{end}_{side}',backing,state='separate',mated=(0,dy,dz,*q),break_force=12.0,break_torque=.45))

# Open supply carton and neighbouring carton. These do not move in this clip.
def open_carton(name,x,y,w,d,h):
    scene.add(rss.slab(name=name,half=(w/2,d/2,.006),at=(x,y,.006),color=CARD,finish=kraft))
    for side,dx,dy,hx,hy in [('front',0,-d/2,w/2,.004),('back',0,d/2,w/2,.004),('left',-w/2,0,.004,d/2),('right',w/2,0,.004,d/2)]:
        scene.add(rss.slab(name=f'{name}_{side}',half=(hx,hy,h/2),at=(x+dx,y+dy,.012+h/2),color=CARD,finish=kraft))
    for side,dx,dy,hx,hy,rx,ry in [('front',0,-d/2-.065,w/2,.085,40,0),('back',0,d/2+.055,w/2,.085,-50,0),('left',-w/2-.055,0,.085,d/2,0,-50),('right',w/2+.055,0,.085,d/2,0,50)]:
        # Slab orientation, Euler converted to quaternion.
        rx,ry=math.radians(rx)/2,math.radians(ry)/2
        q=(math.sin(rx)*math.cos(ry),math.cos(rx)*math.sin(ry),-math.sin(rx)*math.sin(ry),math.cos(rx)*math.cos(ry))
        scene.add(rss.slab(name=f'{name}_{side}_flap',half=(hx,hy,.0025),at=(x+dx,y+dy,.012+h+.03,*q),color=(.57,.40,.24),finish=kraft))
open_carton('supply_box',.30,.70,.42,.39,.28)
open_carton('empty_supply_box',-.27,.66,.45,.40,.27)

bag_mat=replace(rss.bags.CANVAS, thickness=.00018,areal_density=.13,shell_young=1.5e6,particle_radius=.002,friction=.7)
for i,x in enumerate([.195,.40],1):
    scene.add(rss.box(name=f'hardware_parts_{i}',half=(.045,.026,.004),at=(x,.70,.020),mass=.10,color=(.18,.20,.20),finish=Finish(metallic=.6,roughness=.4)))
    spec=rss.bag(name=f'hardware_bag_{i}',size=(.17,.14),cells=(17,14),at=(x,.70,.014),material=bag_mat,lip=.0,lip_angle=0,settle_frames=90,mass_damping=6,color=(.76,.79,.78),finish=Finish(roughness=.28,opacity=.5))
    scene.add(replace(spec,entity='hardware_pouch'))

# Blue warehouse rack, yellow floor boundary and stock cartons.
for x in [-.86,.67]:
    scene.add(rss.slab(name=f'rack_post_{str(x).replace("-","m").replace(".","_")}',half=(.035,.045,1.0),at=(x,.97,1.0),color=(.015,.19,.45)))
scene.add(rss.slab(name='rack_crossbeam',half=(.80,.032,.035),at=(-.09,1.01,.37),color=(.02,.21,.48)))
scene.add(rss.slab(name='yellow_floor_line',half=(.86,.014,.00015),at=(-.13,.385,.0002),color=(.55,.43,.08)))
for i,(x,y) in enumerate([(-.80,.65),(-1.10,1.45),(-.22,1.27),(.34,1.25)]):
    scene.add(rss.box(name=f'stock_carton_{i}',half=(.20,.18,.16),at=(x,y,.16),static=True,color=(.44,.29,.16),finish=kraft))
scene.cameras.append(rss.CameraSpec(name='ego',width=960,height=840,fov_y=77,eye=(.02,-.53,1.21),look_at=(0,.35,.02)))
scene.cameras.append(rss.CameraSpec(name='side',width=960,height=840,fov_y=60,eye=(1.45,-.5,.85),look_at=(0,.35,.17)))
scene.regions.append(rss.RegionSpec(name='shipping_interior',frame='shipping_box',xy_ranges=(-.217,-.117,.217,.117),z_range=(-.139,.139)))
FREE_OBJECTS=['shipping_box','tape_dispenser','bottom_tape_backing','top_tape_backing','bottom_packing_tape','top_packing_tape','hardware_bag_1','hardware_bag_2','hardware_parts_1','hardware_parts_2']

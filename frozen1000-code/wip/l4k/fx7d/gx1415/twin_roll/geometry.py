"""Rigid caster/tool geometry. Threads are convex contact geometry, never a latch."""
from dataclasses import dataclass
from functools import lru_cache
import math
import numpy as np
import newton
import warp as wp
from scipy.spatial import ConvexHull
import robosimstudio as rss
from robosimstudio.scene.handles import EntityHandle
from robosimstudio.core.render.finish import Finish

BLACK=(0.025,0.028,0.032)
SILVER=(0.78,0.81,0.84)
PITCH=.003
ROOT=.0030
CREST=.0045
NUT_INNER=.00485
NUT_TIP=.00345
NUT_HALF=.0045
IDENT=(0.,0.,0.,1.)

def qaxis(axis,angle):
    a=np.asarray(axis,dtype=float); a/=np.linalg.norm(a)
    return tuple(a*np.sin(angle/2))+(math.cos(angle/2),)

def box(half, p=(0,0,0), color=BLACK, q=IDENT, collision=True):
    return ('box',tuple(half),tuple(p),q,color,collision)

def cyl(r,h,p=(0,0,0),color=BLACK,q=IDENT,collision=True):
    return ('cylinder',(r,h),tuple(p),q,color,collision)

def mesh_part(vertices,p=(0,0,0),color=SILVER,q=IDENT,collision=True):
    return ('mesh',tuple(map(tuple,vertices)),tuple(p),q,color,collision)

@lru_cache(None)
def convex_mesh(vertices):
    v=np.asarray(vertices,dtype=np.float32)
    hull=ConvexHull(v)
    faces=hull.simplices.copy()
    for i,face in enumerate(faces):
        a,b,c=v[face]
        if np.dot(np.cross(b-a,c-a),hull.equations[i,:3])<0:
            faces[i]=face[[0,2,1]]
    return newton.Mesh(v,faces.astype(np.int32).reshape(-1))

def ring_parts(outer=.0081,inner=NUT_INNER,half=NUT_HALF,n=12,color=SILVER):
    out=[]
    for i in range(n):
        a,b=2*math.pi*i/n,2*math.pi*(i+1)/n
        # Outer hexagon, inner dodecagon. Its bore remains open in every solver.
        def ro(t):
            return outer*math.cos(math.pi/6)/math.cos((t+math.pi/6)%(math.pi/3)-math.pi/6)
        v=[(r*math.cos(t),r*math.sin(t),z) for z in (-half,half)
           for t in (a,b) for r in (inner,ro(t))]
        out.append(mesh_part(v,color=color))
    return out

def thread_parts(*, internal=False, turns=3, segments=18, center=0.):
    """Trapezoidal right-hand helices, each short span a convex polyhedron.

    Matching internal/external profiles have 0.30 mm axial and 0.45 mm
    radial clearance. No joint, force hook, attachment, or state transition.
    """
    parts=[]
    r0,r1=(NUT_INNER,NUT_TIP) if internal else (ROOT,CREST)
    # Complementary crest halfway between external crests.
    phase=PITCH*.5 if internal else 0.
    for i in range(turns*segments):
        a=2*math.pi*i/segments; b=2*math.pi*(i+1)/segments
        verts=[]
        for t in (a,b):
            z=center+PITCH*(t/(2*math.pi)-turns/2)+phase
            for r,dz in ((r0,-PITCH*.38),(r1,-PITCH*.08),(r1,PITCH*.08),(r0,PITCH*.38)):
                zz=z+dz
                if internal: zz=max(-NUT_HALF,min(NUT_HALF,zz))
                verts.append((r*math.cos(t),r*math.sin(t),zz))
        if np.ptp(np.asarray(verts)[:,2])>1e-6:
            parts.append(mesh_part(verts))
    return parts

def nut_parts(threaded=True):
    return ring_parts()+ (thread_parts(internal=True,turns=4) if threaded else [])

def bolt_parts(p,q=IDENT):
    out=[cyl(ROOT,.0075,p,SILVER,q)]
    for kind,data,pos,rot,color,col in thread_parts(turns=4):
        out.append((kind,data,tuple(np.asarray(p)+np.asarray(wp.quat_rotate(wp.quat(*q),wp.vec3(*pos)))),q,color,col))
    return out

@dataclass(frozen=True,kw_only=True)
class CompoundSpec:
    name:str
    at:tuple
    parts:tuple
    quat:tuple=IDENT
    mass:float=.5
    wheels:bool=False
    friction:float=.65
    entity:str='caster_compound'
    stage:str='objects'
    sim:object=None

@rss.register_entity('caster_compound')
class Compound(rss.Entity):
    domain='rigid'
    def build(self,builder,episode):
        s=self.spec
        pose=self.placed((*s.at,*s.quat))
        xf=wp.transform(wp.vec3(*pose[:3]),wp.quat(*pose[3:]))
        factor=.00003 if s.name.startswith(('nut_','supply_nut_')) else .004
        inertia=wp.mat33(s.mass*factor,0,0,0,s.mass*factor,0,0,0,s.mass*factor*1.5)
        if s.wheels:
            self.body=builder.add_link(xform=xf,label=s.name,mass=s.mass,inertia=inertia,lock_inertia=True)
            joints=[builder.add_joint_free(child=self.body,label=s.name+'_free')]
        else:
            self.body=builder.add_body(xform=xf,label=s.name,mass=s.mass,inertia=inertia,lock_inertia=True)
            joints=[]
        self.coord_start=builder.joint_q_start[builder.joint_count-1]
        self.bodies=[self.body]
        cfg=builder.default_shape_cfg.copy()
        cfg.density=0.;cfg.mu=s.friction;cfg.mu_torsional=.00001;cfg.mu_rolling=.00001
        cfg.ke=1e6;cfg.kd=1000.;cfg.gap=.00015;cfg.margin=0.
        for i,part in enumerate(s.parts): self.add_part(builder,self.body,part,cfg,f'{s.name}_{i}')
        if s.wheels:
            for ix,x in enumerate((-.073,.073)):
                for iz,z in enumerate((-.032,.032)):
                    local=wp.transform(wp.vec3(x,0,z),wp.quat_identity())
                    child=builder.add_link(xform=wp.transform_multiply(xf,local),label=f'{s.name}_wheel_{ix}_{iz}',mass=.18,inertia=wp.mat33(.0003,0,0,0,.0003,0,0,0,.0005),lock_inertia=True)
                    self.bodies.append(child)
                    j=builder.add_joint_revolute(self.body,child,parent_xform=local,axis=(0,0,1),target_ke=0.,target_kd=0.,damping=.002,friction=.001,limit_lower=-1e6,limit_upper=1e6,label=f'{s.name}_axle_{ix}_{iz}')
                    joints.append(j)
                    tcfg=cfg.copy();tcfg.mu_rolling=.0005  # f7d test only: PU caster tyre rolling resistance (c_rr ~0.01 x r 52 mm)
                    self.add_part(builder,child,cyl(.052,.0235,color=(.018,.020,.023)),tcfg,f'{s.name}_tire_{ix}_{iz}')
                    self.add_part(builder,child,cyl(.045,.024,color=(.04,.043,.046),collision=False),cfg,f'{s.name}_hub_{ix}_{iz}')
                    for k in range(24):
                        a=k*2*math.pi/24
                        self.add_part(builder,child,box((.00065,.006,.0007),p=(.045*math.cos(a),.045*math.sin(a),.0245 if iz else -.0245),q=qaxis((0,0,1),a),color=(.07,.074,.078),collision=False),cfg,f'{s.name}_rib_{ix}_{iz}_{k}')
            builder.add_articulation(joints,label=s.name+'_assembly')
    def add_part(self,builder,body,part,cfg,label):
        kind,data,p,q,color,collision=part
        c=cfg.copy(); c.has_shape_collision=collision;c.has_particle_collision=collision
        if not collision:c.density=0.
        kw=dict(body=body,xform=wp.transform(wp.vec3(*p),wp.quat(*q)),cfg=c,label=label,color=color)
        if kind=='box':builder.add_shape_box(hx=data[0],hy=data[1],hz=data[2],**kw)
        elif kind=='cylinder':builder.add_shape_cylinder(radius=data[0],half_height=data[1],**kw)
        else:builder.add_shape_convex_hull(mesh=convex_mesh(data),**kw)
    def handle(self,model):
        shapes=self.range.shape_indices
        return EntityHandle(name=self.name,body=self.body,bodies=tuple(self.bodies),coord_start=self.coord_start,shapes=shapes,bbox=np.array((.0162,.0162,.009) if self.name.startswith('nut_') else (.25,.11,.17)))
    def apply_display(self,builder):
        super().apply_display(builder)
        for i in self.range.shape_indices:
            c=builder.shape_color[i]
            self.finishes[i]=Finish(roughness=.25,metallic=.60) if min(c)>.25 else Finish(roughness=.55)
            if '_tire_' in builder.shape_label[i]: self.finishes[i]=Finish(roughness=.62,texture='assets/tire_tread.png',uv_scale=(9.6,9.6))

def caster_parts(threaded=True):
    out=[]
    for side in (-1,1):
        z=side*.0615
        out += [cyl(.033,.0055,(x,0,z),BLACK) for x in (-.073,.073)]
        out += [box((.073,.022,.0055),(0,0,z)),box((.028,.030,.0055),(.01,.022,z))]
        # Hollow mounting boss, visible through its opening.
        for k in range(12):
            a=2*math.pi*k/12
            out.append(box((.004,.005,.006),(.012+math.cos(a)*.014,.044+math.sin(a)*.014,z),q=qaxis((0,0,1),a)))
        for x in (-.073,.073):
            q=IDENT if side==1 else qaxis((1,0,0),math.pi)
            out += bolt_parts((x,0,side*.0745),q) if threaded else [cyl(.004,.0075,(x,0,side*.0745),SILVER,q)]
    out+=[box((.083,.010,.006),(0,0,0)),cyl(.012,.055,(0,.037,0),BLACK)]
    return out

def driver_parts():
    # Body local z: output spindle toward -z, air inlet toward +z.
    out=[cyl(.021,.045,(0,0,0),(.025,.10,.08)),cyl(.022,.007,(0,0,.044),SILVER),cyl(.015,.022,(0,0,-.062),(.06,.07,.07)),cyl(.011,.015,(0,0,-.093),SILVER),box((.007,.012,.030),(.021,0,.002),(.06,.06,.06))]
    for z in (.054,.065,.077):out.append(cyl(.014,.003,(0,0,z),SILVER))
    out += [cyl(.007,.017,(0,0,.092),(.35,.31,.14))]
    # Six socket walls leave a real hexagonal recess around a nut.
    for k in range(6):
        a=2*math.pi*k/6
        out.append(box((.002,.0045,.006),(.0094*math.cos(a),.0094*math.sin(a),-.111),SILVER,qaxis((0,0,1),a)))
    return out

def compound(name,at,parts,**kwargs):
    return CompoundSpec(name=name,at=at,parts=tuple(parts),sim=rss.SimRequirements(domain='rigid',contacts=rss.contacts_with('surface','fixtures','objects','robot')),**kwargs)

@dataclass(frozen=True,kw_only=True)
class SupplySpec:
    """A collection, not a compound: every nut has its own free joint/body."""
    name:str
    placements:tuple
    parts:tuple
    entity:str='loose_nut_supply'
    stage:str='objects'
    sim:object=None

@rss.register_entity('loose_nut_supply')
class LooseSupply(Compound):
    def build(self,builder,episode):
        cfg=builder.default_shape_cfg.copy()
        cfg.density=0.;cfg.mu=.55;cfg.ke=1e6;cfg.kd=1000.;cfg.gap=.00015
        self.bodies=[]
        for i,(pos,quat) in enumerate(self.spec.placements):
            pose=self.placed((*pos,*quat))
            b=builder.add_body(xform=wp.transform(wp.vec3(*pose[:3]),wp.quat(*pose[3:])),label=f'{self.name}_{i:03d}',mass=.008,inertia=wp.mat33(2.4e-7,0,0,0,2.4e-7,0,0,0,3.6e-7),lock_inertia=True)
            if not self.bodies:
                self.body=b;self.coord_start=builder.joint_q_start[builder.joint_count-1]
            self.bodies.append(b)
            for j,part in enumerate(self.spec.parts):self.add_part(builder,b,part,cfg,f'{self.name}_{i:03d}_{j}')

def loose_supply(positions,angles):
    return SupplySpec(name='supply_nuts',placements=tuple((tuple(p),qaxis((0,0,1),a)) for p,a in zip(positions,angles)),parts=tuple(ring_parts(n=6,inner=.00585)),sim=rss.SimRequirements(domain='rigid',contacts=rss.contacts_with('surface','fixtures','objects','robot','self'),self_contact=True))

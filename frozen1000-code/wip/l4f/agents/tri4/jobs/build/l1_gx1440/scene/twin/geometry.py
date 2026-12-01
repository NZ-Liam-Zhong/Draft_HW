"""Twin-local compound rigid geometry and open polyethylene bag surface."""
from dataclasses import dataclass
import numpy as np
import newton
import warp as wp
import robosimstudio as rss
from robosimstudio.specs import ObjectSpec
from robosimstudio.specs.asset import ShapeSpec
from robosimstudio.domains.rigid.entity import EntityRigid
from robosimstudio.scene.build.bodies import set_body_mass
from robosimstudio.scene.registry import register_entity
from robosimstudio_materials.bag import EntityBagSuperdex

@dataclass(frozen=True, kw_only=True)
class CompoundSpec(ObjectSpec):
    entity: str = 'twin_compound'
    parts: tuple = ()
    visual_mesh: str = ""
    shape: ShapeSpec = ShapeSpec(kind='box', half_extents=(.001,.001,.001))

@register_entity('twin_compound')
class Compound(EntityRigid):
    def build(self, builder, episode):
        pose = self._placed(self._episode_pose(episode))
        xf = wp.transform(tuple(float(v) for v in pose[:3]), wp.quat(*[float(v) for v in pose[3:7]]))
        if self.spec.static:
            body = self._add_welded_link(builder, xf)
        else:
            body = builder.add_body(xform=xf, label=self.spec.name)
            joint = builder.joint_count - 1
            self.coord_start = int(builder.joint_q_start[joint])
            self.dof_start = int(builder.joint_qd_start[joint])
        self.body = body
        cfg=self._contact_cfg(builder)
        if self.spec.visual_mesh: cfg.is_visible=False
        for k,(half,pos,quat) in enumerate(self.spec.parts):
            builder.add_shape_box(body=body, hx=half[0], hy=half[1], hz=half[2], xform=wp.transform(pos,quat), label=f'{self.spec.name}/part{k}', cfg=cfg)
        if self.spec.visual_mesh:
            import trimesh
            mesh=trimesh.load(self.spec.visual_mesh,force='mesh')
            cfg=builder.default_shape_cfg.copy()
            cfg.has_shape_collision=False; cfg.has_particle_collision=False; cfg.density=0.
            builder.add_shape_mesh(body=body,mesh=newton.Mesh(np.asarray(mesh.vertices,dtype=np.float32),np.asarray(mesh.faces,dtype=np.int32).reshape(-1)),cfg=cfg,label=self.spec.name+'/visual')
        if self.spec.mass is not None and not self.spec.static:
            set_body_mass(builder, body, self.spec.mass)

def boxpart(half, pos=(0.,0.,0.), yaw=0.):
    return (tuple(half), tuple(pos), (0.,0.,float(np.sin(yaw/2)),float(np.cos(yaw/2))))

def bracket_parts():
    # 44 x 17 mm stamped mounting plate, two 5 mm through-holes,
    # and a raised channel/strap folded out of 1.4 mm sheet steel.
    p=[boxpart((.0057,.0085,.0007))]
    # Flat rails around the two real holes; smooth visual mesh follows the rounded stamping.
    for x in (-.014,.014):
        p += [boxpart((.0068,.0024,.0007),(x,side*.0061,0)) for side in (-1,1)]
        p += [boxpart((.0028,.0036,.0007),(x+side*.0053,0,0)) for side in (-1,1)]
    p += [boxpart((.006,.0007,.005), (0,s*.0078,.0057)) for s in (-1,1)]
    p.append(boxpart((.006,.0085,.0007),(0,0,.0114)))
    return tuple(p)

@register_entity('open_poly_bag')
@register_entity('open_poly_bag', engine='superdex')
class OpenPolyBag(EntityBagSuperdex):
    """A sewn open bag with a flat supported bottom and irregular folded walls.
    Same BagSpec, host actor and self contact as rss.bag; only its rest mesh differs.
    """
    def surface(self):
        nx,ny = self.spec.cells
        sx,sy = self.spec.size
        # Centre is the bottom's footprint centre. Bottom follows a regular grid;
        # boundary extends into a 5-ring open wall with a wavy unsealed rim.
        v=[]; f=[]
        for i in range(nx+1):
            for j in range(ny+1):
                v.append(((i/nx-.5)*sx*.73,(j/ny-.5)*sy*.73,0.))
        def ix(i,j): return i*(ny+1)+j
        for i in range(nx):
            for j in range(ny):
                a,b,c,d=ix(i,j),ix(i+1,j),ix(i,j+1),ix(i+1,j+1)
                f.extend([(a,c,b),(b,c,d)])
        edge=[ix(i,0) for i in range(nx)]+[ix(nx,j) for j in range(ny)]+[ix(i,ny) for i in range(nx,0,-1)]+[ix(0,j) for j in range(ny,0,-1)]
        base=np.array(v)[edge]; old=edge
        height=self.spec.lip
        for k in range(1,6):
            t=k/5; ring=[]
            for j,pt in enumerate(base):
                a=2*np.pi*j/len(base)
                spread=1+.29*t+.045*t*np.sin(9*a+.7)
                z=height*t*(.88+.12*np.sin(3*a)+.075*np.sin(11*a))
                ring.append(len(v)); v.append((pt[0]*spread,pt[1]*spread,z))
            for j in range(len(ring)):
                n=(j+1)%len(ring)
                f.extend([(old[j],old[n],ring[j]),(old[n],ring[n],ring[j])])
            old=ring
        self.top=np.array([old[:len(old)//2]],dtype=np.int64)
        self.bottom=np.array([old[len(old)//2:][::-1]],dtype=np.int64)
        return np.array(v,dtype=float),np.array(f,dtype=np.int64)

from robosimstudio_materials.cloth import EntityCloth
from robosimstudio_materials.bag import EntityBag
from robosimstudio.specs.physics import SimRequirements

@register_entity('vbd_open_bag')
class VbdOpenBag(EntityCloth):
    """The same sewn BagSpec shell integrated with its contents on VBD.
    No pinned nodes, no rigid substitute: all 717 nodes are active cloth.
    """
    surface = OpenPolyBag.surface
    def sim_requirements(self):
        return SimRequirements(domain='cloth',self_contact=True)

@register_entity('vbd_wrapper')
class VbdWrapper(EntityCloth):
    def surface(self):
        v,f=EntityBag.surface(self)
        x,y=v[:,0],v[:,1]
        v[:,2] += .0025*np.sin(x*310+.7)*np.sin(y*235+.2)
        return v,f
    def sim_requirements(self):
        return SimRequirements(domain='cloth',self_contact=True)

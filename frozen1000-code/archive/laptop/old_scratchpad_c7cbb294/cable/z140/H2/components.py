"""Task-local compound rigid bodies and a pinned cloth backdrop.

Geometry is in metres; each Compound remains one freely moving rigid body.
No pose updates, attachments, or task-driving code are used.
"""
from dataclasses import dataclass, field
import math
import numpy as np
import newton
import warp as wp
import robosimstudio as rss
from robosimstudio.domains.rigid.entity import EntityRigid
from robosimstudio.scene.build.bodies import set_body_mass
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.cloth import EntityCloth


@dataclass(frozen=True, kw_only=True)
class CompoundSpec(rss.ObjectSpec):
    entity: str = "gladom_compound"
    shape: rss.ShapeSpec = field(default_factory=rss.ShapeSpec)
    parts: tuple = ()


@rss.register_entity("gladom_compound")
class Compound(EntityRigid):
    def build(self, builder, episode):
        pose = self._placed(self._episode_pose(episode))
        transform = wp.transform(tuple(float(v) for v in pose[:3]), wp.quat(*map(float, pose[3:])))
        if self.spec.static:
            self.body = self._add_welded_link(builder, transform)
        else:
            self.body = builder.add_body(xform=transform, label=self.name)
            j = builder.joint_count - 1
            self.coord_start = int(builder.joint_q_start[j])
            self.dof_start = int(builder.joint_qd_start[j])
        self.part_styles = {}
        for i, p in enumerate(self.spec.parts):
            cfg = self._contact_cfg(builder)
            cfg.density = self.spec.density
            if not p.get("collision", True):
                cfg.has_shape_collision = False
                cfg.has_particle_collision = False
                cfg.density = 0.0
            xform = wp.transform(tuple(map(float, p.get("pos", (0, 0, 0)))), wp.quat(*map(float, p.get("quat", (0, 0, 0, 1)))))
            kw = dict(body=self.body, xform=xform, cfg=cfg, label=f"{self.name}/{i:03d}")
            kind = p["kind"]
            if kind == "mesh":
                mesh = newton.Mesh(np.asarray(p["vertices"], np.float32), np.asarray(p["faces"], np.int32).ravel())
                s = builder.add_shape_mesh(mesh=mesh, **kw)
            elif kind == "box":
                s = builder.add_shape_box(hx=p["half"][0], hy=p["half"][1], hz=p["half"][2], **kw)
            elif kind == "sphere":
                s = builder.add_shape_sphere(radius=p["radius"], **kw)
            else:
                fn = builder.add_shape_capsule if kind == "capsule" else builder.add_shape_cylinder
                s = fn(radius=p["radius"], half_height=p["half_height"], **kw)
            if not p.get("visible", True):
                builder.shape_flags[s] &= ~int(newton.ShapeFlags.VISIBLE)
            self.part_styles[s] = (p.get("color"), p.get("finish"))
        if self.spec.mass is not None and not self.spec.static:
            set_body_mass(builder, self.body, self.spec.mass)

    def apply_display(self, builder):
        super().apply_display(builder)
        for s, (color, finish) in self.part_styles.items():
            if color is not None:
                builder.shape_color[s] = tuple(color)
            if finish is not None:
                self.finishes[s] = finish


@rss.register_entity("gladom_fixed_drape")
class FixedDrape(EntityCloth):
    """The distant curtain uses the shipped cloth membrane, fixed at its rest shape."""
    def build(self, builder, episode):
        start = builder.particle_count
        super().build(builder, episode)
        for i in range(start, builder.particle_count):
            builder.particle_mass[i] = 0.0


def cylinder(radius, height, pos=(0, 0, 0), **kw):
    return dict(kind="cylinder", radius=radius, half_height=height/2, pos=pos, **kw)


def box(half, pos=(0, 0, 0), **kw):
    return dict(kind="box", half=half, pos=pos, **kw)


def rod(a, b, radius, capsule=False, **kw):
    a, b = np.array(a, float), np.array(b, float)
    d = b-a
    length = float(np.linalg.norm(d))
    v = d/length
    if v[2] < -0.999999:
        q = (1, 0, 0, 0)
    else:
        q = np.r_[np.cross((0, 0, 1), v), 1+v[2]]
        q /= np.linalg.norm(q)
        q = tuple(q)
    return dict(kind="capsule" if capsule else "cylinder", pos=tuple((a+b)/2), quat=q, radius=radius, half_height=length/2, **kw)


def lathe(profile, segments=128, **kw):
    """Closed surface of revolution from a closed radial/z profile."""
    verts = [(r*math.cos(2*math.pi*i/segments), r*math.sin(2*math.pi*i/segments), z)
             for r,z in profile for i in range(segments)]
    faces=[]
    for j in range(len(profile)):
        for i in range(segments):
            a=j*segments+i; b=j*segments+(i+1)%segments
            c=((j+1)%len(profile))*segments+(i+1)%segments
            d=((j+1)%len(profile))*segments+i
            faces.extend([(a,b,c),(a,c,d)])
    return dict(kind="mesh", vertices=verts, faces=faces, **kw)


def annulus(radius, inner, half_height, z, segments=48, **kw):
    return lathe([(inner,z-half_height),(radius,z-half_height),(radius,z+half_height),(inner,z+half_height)], segments, **kw)


def ring_parts(radius, tube, z, n=64, **kw):
    parts=[]
    for i in range(n):
        a=2*math.pi*i/n; b=2*math.pi*(i+1)/n
        parts.append(rod((radius*math.cos(a),radius*math.sin(a),z), (radius*math.cos(b),radius*math.sin(b),z), tube, capsule=True, **kw))
    return parts


def tab(z, outer=.010, inner=.0032, thickness=.003):
    # Ring of convex trapezoids retains a genuine clearance hole for a screw.
    parts=[]
    for i in range(16):
        t=2*math.pi*i/16; dt=2*math.pi/16
        vs=[]
        for zz in [z-thickness/2,z+thickness/2]:
            for r,a in [(inner,t),(outer,t),(outer,t+dt),(inner,t+dt)]:
                vs.append((r*math.cos(a),r*math.sin(a),zz))
        fs=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
        parts.append(dict(kind="mesh",vertices=vs,faces=fs))
    return parts


def leg_frame(top_tab, bottom_tab):
    parts=[]
    for x in [-.235,.235]:
        parts.append(cylinder(.007, .516, (x,0,.260)))
        # Slightly broader moulded white feet, present on the reference tubes.
        parts.append(cylinder(.0077,.004,(x,0,.002)))
        parts.append(cylinder(.0071,.002,(x,0,.519)))
    for height,tab_z in [(.472,top_tab),(.035,bottom_tab)]:
        for sign in [-1,1]:
            parts.append(rod((sign*.235,0,height),(sign*.022,0,height),.0057))
            parts.append(box((.007,.0035,.0015),(sign*.015,0,tab_z)))
        parts += tab(tab_z)
    return parts


def pleated_mesh(width=5.4,height=2.7,nx=240,nz=8):
    verts=[];faces=[]
    for j in range(nz+1):
        z=.02+height*j/nz
        for i in range(nx+1):
            x=-width/2+width*i/nx
            y=.042*math.cos(2*math.pi*x/.13)+.010*math.cos(4*math.pi*x/.13)
            verts.append((x,y,z))
    for j in range(nz):
        for i in range(nx):
            a=j*(nx+1)+i;b=a+1;c=a+nx+2;d=a+nx+1
            faces.extend([(a,c,b),(a,d,c)])
    return verts,faces

# A packed canvas equipment bag in the distant room. The two-layer sewn shell
# is the shipped bag implementation, with an inflated rest shape around its load.
from robosimstudio_materials.bag import EntityBagSuperdex

@rss.register_entity("gladom_room_bag")
@rss.register_entity("gladom_room_bag", engine="superdex")
class RoomBag(EntityBagSuperdex):
    def surface(self):
        vertices, faces = super().surface()
        length, width = self.spec.size
        u=np.clip((vertices[:,0]+length/2)/length,0,1)
        v=np.clip((vertices[:,1]+width/2)/width,0,1)
        sign=np.sign(vertices[:,2])
        depth=.075*np.sin(np.pi*v)**.35 * np.sin(np.pi*u/2)**.45
        vertices[:,2]=sign*depth
        # Both handles are sewn to the mouth's existing two layers.
        vs=list(map(tuple,vertices));fs=list(map(tuple,faces))
        for grid,side in [(self.top,1),(self.bottom,-1)]:
            row=self.spec.cells[0]
            j0=3;j1=self.spec.cells[1]-4
            prev=(int(grid[row,j0]),int(grid[row,j0+1]))
            for k in range(1,13):
                t=k/13
                yy=(1-t)*(j0+.5)/self.spec.cells[1]*width+t*(j1+.5)/self.spec.cells[1]*width-width/2
                xx=length/2+.21*math.sin(math.pi*t)
                if k==12:
                    nxt=(int(grid[row,j1+1]),int(grid[row,j1]))
                else:
                    nxt=(len(vs),len(vs)+1)
                    zz=side*.066
                    dx=.21*math.pi*math.cos(math.pi*t)
                    dy=(j1-j0)/self.spec.cells[1]*width
                    normal=np.array([-dy,dx]);normal/=np.linalg.norm(normal)
                    vs.extend([(xx-.009*normal[0],yy-.009*normal[1],zz),(xx+.009*normal[0],yy+.009*normal[1],zz)])
                fs.extend([(prev[0],nxt[0],nxt[1]),(prev[0],nxt[1],prev[1])])
                prev=nxt
        return np.asarray(vs,float),np.asarray(fs,np.int64)


    def on_scene_ready(self,pipeline):
        # This packed background bag is a room fixture. Permanent compliant
        # node constraints preserve its measured silhouette, including handles.
        # They are captured with the host scene and survive reset.
        from robosimstudio.domains.capabilities import host_bridge
        self.bridge=host_bridge(pipeline,self.name)
        entry=next(e for e in self.bridge.actors if e.get("entity",e["name"])==self.name)
        actor=entry["actor"]
        handle=actor.get_handle()
        targets=pipeline.state_0.particle_q.numpy()[self.particles]
        self.fixture_constraints=[]
        for i,p in enumerate(targets):
            self.fixture_constraints.append(self.bridge.scene_of(0).create_deformable_node_position_constraint(stiffness=2e5,damping=100.0,saturation=-1.0,node_index=i,position=list(map(float,p)),actor=handle))
        super().on_scene_ready(pipeline)
        # A room fixture in Isaac too: its nodes are weightless in the model (after SuperDex took its masses),
        # so the exporter pins them where they are, as it does the curtain's.
        m=pipeline.model.particle_mass.numpy(); m[self.particles]=0.0; pipeline.model.particle_mass.assign(m)


from robosimstudio_materials.rod.superdex import EntityRodSuperdex
from dataclasses import replace

@rss.register_entity("gladom_room_cable")
@rss.register_entity("gladom_room_cable",engine="superdex")
class RoomCable(EntityRodSuperdex):
    """A real cable kind, clipped along its installed route in the room."""
    def host_actor(self):
        actor=super().host_actor()
        return replace(actor,params={**actor.params,"anchors":list(range(self.spec.segments+1)),"anchor_twists":list(range(self.spec.segments))})

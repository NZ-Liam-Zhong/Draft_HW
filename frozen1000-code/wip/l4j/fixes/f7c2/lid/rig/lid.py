# lid.py: thin film (bag film params of fcf71dbd) draped over a static 2 mm slab (SDF mirror, smoothing 0.5 mm like RSS mirrors);
# reports max vertex penetration into the slab. env: NX NY R CET CTET T OFF(x offset of film centre from slab edge) TENS(end mass kg)
import os, time, numpy as np
from robosimstudio.engines.superdex.bridge import ensure_initialized, _root_reader
E=os.environ.get
NX=int(E('NX','16')); NY=int(E('NY','14')); W=float(E('W','0.095')); H=float(E('H','0.08')); R=float(E('R','0.0016'))
T=float(E('T','1.0')); OFF=float(E('OFF','0.0')); CET=E('CET'); SUB=int(E('SUB','2'))
p=ensure_initialized(4)
sc=p.create_scene('lid'); sc.set_gravity([0,0,-9.81])
sp=sc.get_solver_params(); sp.linear_solver.solver_type=p.LinearSolverType.LDLT; sp.non_linear_solver.max_iter=4; sc.set_solver_params(sp)
ct=p.ContactParams(coulomb_friction_coefficient=0.5, penalty_smoothing_half_distance=5e-4, friction_falloff_vel=0.01)
sc.create_rigid_actor(name='ground', layer='mirror', shape=p.create_plane_shape(normal=[0,0,1],distance=0.0), is_static=True,
    collider_type=p.ColliderType.AUTO, world_from_local=p.TransformRT(rotation=p.Quaternion(0,0,0,1),translation=[0,0,0]), contact=ct)
# slab 42 x 42 x 2 mm, top at z=17.5 mm, on a 15.5 mm pedestal box (40x40) like the plastic box walls
def box(hx,hy,hz):
    v=np.array([[sx*hx,sy*hy,sz*hz] for sx in (-1,1) for sy in (-1,1) for sz in (-1,1)])
    f=[(0,1,3),(0,3,2),(4,6,7),(4,7,5),(0,4,5),(0,5,1),(2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)]
    return p.create_tri_mesh_shape(coordinates=v.ravel(),connectivity=np.array(f,dtype=np.int32).ravel())
LID=(0.021,0.021,0.001); LZ=0.0165
sc.create_rigid_actor(name='lid', layer='mirror', shape=box(*LID), is_static=True, collider_type=p.ColliderType.SDF,
    world_from_local=p.TransformRT(rotation=p.Quaternion(0,0,0,1),translation=[0,0,LZ]), contact=ct)
sc.create_rigid_actor(name='body', layer='mirror', shape=box(0.019,0.019,0.0075), is_static=True, collider_type=p.ColliderType.SDF,
    world_from_local=p.TransformRT(rotation=p.Quaternion(0,0,0,1),translation=[0,0,0.0075]), contact=ct)
xs=np.linspace(-W/2,W/2,NX+1)+0.021+OFF; ys=np.linspace(-H/2,H/2,NY+1)
V=np.array([(x,y,LZ+0.001+R+0.003) for y in ys for x in xs]); F=[]
for j in range(NY):
    for i in range(NX):
        v=j*(NX+1)+i; F+=[(v,v+1,v+NX+2),(v,v+NX+2,v+NX+1)]
F=np.array(F)
th=1.2e-4; mat=p.experimental.shell_material_params_from3d_isotropic(8e7,0.3,0.11/th,th)
c=V.mean(0)
shp=p.create_tri_mesh_shape(coordinates=(V-c).ravel(),connectivity=F.astype(np.int32).ravel())
s=p.experimental.ShellActorParams(name='film',shape=shp,material=mat,world_from_local=p.TransformRT(rotation=p.Quaternion(0,0,0,1),translation=[float(x) for x in c]))
s.point_cloud_collider.radius=R; s.point_cloud_collider.self_contact=True
if CET: s.contact_element_type=getattr(p.ActorBoundaryElementType,CET); s.point_cloud_collider.collider_triangle_element_type=getattr(p.ActorBoundaryElementType,CET)
cc=s.contact; cc.coulomb_friction_coefficient=0.4; s.contact=cc
a=p.experimental.create_shell_actor(sc,s); a.register_query(p.QueryType.NODE_POSITIONS)
def pen():
    P=_root_reader(a)(); d=P-np.array([0,0,LZ]); q=np.abs(d)-np.array(LID); inside=np.all(q<0,axis=1)
    depth=np.where(inside,-np.max(q,axis=1),0.0)  # distance to nearest face for inside points
    return inside.sum(), depth.max()*1e3, P[:,2].min()*1e3
dt=0.002/SUB; n=int(round(T/dt)); t0=time.time()
print('cfg',dict(NX=NX,NY=NY,R=R,CET=CET,OFF=OFF),flush=True)
PULL=float(E('PULL','0'))  # final z [m] of the two pulled edges (0 = no pull)
edge=[j*(NX+1)+i for j in range(NY+1) for i in (0,NX)]
for k in range(1,n+1):
    if PULL and k>n//5:
        P0=_root_reader(a)() if k==n//5+1 else P0
        f=min(1.0,(k-n//5)/(n*0.4)); tgt=P0[edge].copy(); tgt[:,2]=P0[edge,2]*(1-f)+PULL*f; tgt[:,0]*= (1+0.02*f)
        a.add_boundary_condition_nodes_world(np.array(edge,dtype=np.int64),tgt.ravel())
    sc.step(dt)
    if k in (n//4,n//2,n): print('t=%.2f inside %d maxdepth_mm %.2f zmin_mm %.1f wall %.0f'%(k*dt,*pen(),time.time()-t0),flush=True)

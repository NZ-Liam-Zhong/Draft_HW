# sc.py: K stacked square cards (edge L, n cells) on a ground plane, SuperDex shell only.
# env: K, L, N, PITCH, R, EXCL, MODE(one|sep), SELF(1/0), T, SUB, CET (contact_element_type), PAD
import os, time, numpy as np
from robosimstudio.engines.superdex.bridge import ensure_initialized, _root_reader
E=os.environ.get
K=int(E('K','4')); L=float(E('L','0.05')); N=int(E('N','3')); PITCH=float(E('PITCH','0.0017'))
R=float(E('R','0.0003')); EXCL=E('EXCL'); MODE=E('MODE','one'); SELF=E('SELF','1')=='1'
T=float(E('T','0.4')); SUB=int(E('SUB','2')); CET=E('CET'); PAD=E('PAD'); SOLVER=E('SOLVER','LDLT')
p=ensure_initialized(4)
sc=p.create_scene('rig'); sc.set_gravity([0,0,-9.81])
sp=sc.get_solver_params(); sp.linear_solver.solver_type=getattr(p.LinearSolverType,SOLVER); sp.non_linear_solver.max_iter=4; sc.set_solver_params(sp)
sc.create_rigid_actor(name='ground', layer='mirror', shape=p.create_plane_shape(normal=[0,0,1],distance=0.0), is_static=True,
    collider_type=p.ColliderType.AUTO, world_from_local=p.TransformRT(rotation=p.Quaternion(0,0,0,1),translation=[0,0,0]),
    contact=p.ContactParams(coulomb_friction_coefficient=0.6))
def card(z0):
    xs=np.linspace(0,L,N+1); V=np.array([(x,y,z0) for y in xs for x in xs]); F=[]
    for j in range(N):
        for i in range(N):
            v=j*(N+1)+i; F+= [(v,v+1,v+N+2),(v,v+N+2,v+N+1)]
    return V,np.array(F)
z0=0.0012
cards=[card(z0+k*PITCH) for k in range(K)]
SH=float(E('SHIFT','0'))
for k,(V,F) in enumerate(cards): V[:,0]+=SH*k*(0.37 if k%2 else 1.0); V[:,1]+=SH*k*0.61
def build(V,F,name):
    th=0.001; ad=0.65
    mat=p.experimental.shell_material_params_from3d_isotropic(1e8,0.3,ad/th,th)
    c=V.mean(0)
    shape=p.create_tri_mesh_shape(coordinates=(V-c).ravel(),connectivity=F.astype(np.int32).ravel())
    sp=p.experimental.ShellActorParams(name=name,shape=shape,material=mat,world_from_local=p.TransformRT(rotation=p.Quaternion(0,0,0,1),translation=[float(x) for x in c]))
    sp.point_cloud_collider.radius=R; sp.point_cloud_collider.self_contact=SELF
    if EXCL: sp.point_cloud_collider.self_contact_exclusion_ratio=float(EXCL)
    if E('CTET'): sp.point_cloud_collider.collider_triangle_element_type=getattr(p.ActorBoundaryElementType,E('CTET'))
    if CET: sp.contact_element_type=getattr(p.ActorBoundaryElementType,CET)
    ct=sp.contact; ct.coulomb_friction_coefficient=0.45
    if E('PEN'): ct.penalty_coefficient=float(E('PEN'))
    if E('SMOOTH'): ct.penalty_smoothing_half_distance=float(E('SMOOTH'))
    if E('THR'): ct.penalty_threshold_default=float(E('THR'))
    if PAD: ct.penalty_threshold_extra_padding=float(PAD)
    sp.contact=ct
    a=p.experimental.create_shell_actor(sc,sp); a.register_query(p.QueryType.NODE_POSITIONS); return a
if MODE=='one':
    off=0; Vs=[];Fs=[]
    for V,F in cards: Vs.append(V); Fs.append(F+off); off+=len(V)
    acts=[build(np.vstack(Vs),np.vstack(Fs),'stack')]
else:
    acts=[build(V,F,f'card{k}') for k,(V,F) in enumerate(cards)]
nv=(N+1)**2
def zs():
    P=np.vstack([_root_reader(a)() for a in acts])
    return np.round(P[:,2].reshape(K,nv).mean(1)*1000,3)
dt=0.002/SUB; steps=int(round(T/dt)); t0=time.time()
print('cfg',dict(K=K,L=L,N=N,PITCH=PITCH,R=R,EXCL=EXCL,MODE=MODE,SELF=SELF,SUB=SUB,CET=CET,PAD=PAD),flush=True); sc.step(1e-6); print('start',zs(),flush=True)
for s in range(1,steps+1):
    sc.step(dt)
    if s in (int(steps*0.1),int(steps*0.5),steps): print('t=%.3f'%(s*dt),zs(),'wall %.1f'%(time.time()-t0),flush=True)

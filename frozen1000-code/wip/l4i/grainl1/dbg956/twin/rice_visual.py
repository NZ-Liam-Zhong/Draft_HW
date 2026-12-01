"""A rice-shaped display skin over the live MPM particles, without extra physics.

The particle centres and their mass remain rss.heap's. Kernel orientations are a
seeded visual approximation: MPM has no individual grain rotation to read.
"""
import numpy as np
from dataclasses import replace
from robosimstudio_materials.granular import EntityHeap
from robosimstudio.scene import register_entity

class RiceKernels:
    def __init__(self):
        self.count=0
    def __call__(self,positions):
        n=len(positions)
        if n!=self.count:
            self.count=n
            rng=np.random.default_rng(956)
            # Eight sides and three latitude rings, with analytical smooth normals.
            rings=[];norms=[]
            for phi in [-np.pi/2,-np.pi/4,0,np.pi/4,np.pi/2]:
                for j in range(8):
                    t=2*np.pi*j/8;rings.append([np.cos(phi)*np.cos(t),np.cos(phi)*np.sin(t),np.sin(phi)])
            self.unit=np.asarray(rings,dtype=np.float32)
            self.faces=np.asarray([[i*8+j,i*8+(j+1)%8,(i+1)*8+(j+1)%8] for i in range(4) for j in range(8)]+[[i*8+j,(i+1)*8+(j+1)%8,(i+1)*8+j] for i in range(4) for j in range(8)],dtype=np.int32)
            yaw=rng.uniform(0,2*np.pi,n);tilt=rng.normal(0,.25,n)
            self.R=np.zeros((n,3,3),dtype=np.float32)
            self.R[:,0,0]=np.cos(yaw)*np.cos(tilt);self.R[:,1,0]=np.sin(yaw)*np.cos(tilt);self.R[:,2,0]=np.sin(tilt)
            self.R[:,0,1]=-np.sin(yaw);self.R[:,1,1]=np.cos(yaw)
            self.R[:,0,2]=-np.cos(yaw)*np.sin(tilt);self.R[:,1,2]=-np.sin(yaw)*np.sin(tilt);self.R[:,2,2]=np.cos(tilt)
            self.scales=np.c_[rng.uniform(.0019,.0027,n),rng.uniform(.0008,.0010,n),rng.uniform(.0007,.0009,n)].astype(np.float32)
        # Cull the fully buried grains in all six directions, so a side view also works.
        ijk=np.floor(positions/.005).astype(int);lo=ijk.min(axis=0)-2;ij=ijk-lo;dims=ij.max(axis=0)+3
        occupied=np.zeros(tuple(dims),bool);occupied[tuple(ij.T)]=True
        exposed=np.zeros(tuple(dims),bool)
        for axis in range(3):
            for step in [-2,-1,1,2]:exposed|=occupied&~np.roll(occupied,step,axis=axis)
        ids=np.flatnonzero(exposed[tuple(ij.T)])
        scale=self.scales[ids];R=self.R[ids]
        local=self.unit[None,:,:]*scale[:,None,:]
        verts=np.einsum('nij,nvj->nvi',R,local)+positions[ids,None,:]
        normals=np.einsum('nij,nvj->nvi',R,self.unit[None,:,:]/scale[:,None,:]);normals/=np.linalg.norm(normals,axis=2,keepdims=True)
        faces=(self.faces[None,:,:]+np.arange(len(ids))[:,None,None]*len(self.unit)).reshape(-1,3)
        return verts.reshape(-1,3).astype(np.float32),faces.astype(np.int32),normals.reshape(-1,3).astype(np.float32)

@register_entity('kitchen_rice')
class KitchenRice(EntityHeap):
    def handle(self,model):
        h=super().handle(model)
        h.surface=RiceKernels()
        return h

def kernel_heap(spec):
    return replace(spec,entity='kitchen_rice')

"""Free plastic wipe-packet wrapper on the shipped SuperDex bag kind.

The hidden underside is open so the compressed wipe stack rests directly on
the bench. The visible roof and side seams remain a deformable shell.
"""
from dataclasses import dataclass
import numpy as np
from robosimstudio_materials.bag import BagSpec, EntityBagSuperdex
from robosimstudio.scene.registry import register_entity

@dataclass(frozen=True,kw_only=True)
class PacketSpec(BagSpec):
    entity: str = 'filled_wipe_packet'
    height: float = .034

@register_entity('filled_wipe_packet')
@register_entity('filled_wipe_packet',engine='superdex')
class EntityPacket(EntityBagSuperdex):
    def surface(self):
        nx,ny=self.spec.cells
        lx,ly=self.spec.size
        verts=[]
        for i in range(nx+1):
            for j in range(ny+1):
                s=i/nx;t=j/ny
                bulge=(max(0,np.sin(np.pi*s))*max(0,np.sin(np.pi*t)))**.15
                verts.append((lx*(s-.5),ly*(t-.5),.0008+self.spec.height*bulge))
        faces=[]
        for i in range(nx):
            for j in range(ny):
                a=i*(ny+1)+j;b=(i+1)*(ny+1)+j;c=a+1;d=b+1
                faces.extend([(a,b,d),(a,d,c)])
        self.top=np.arange(len(verts)).reshape(nx+1,ny+1)
        self.bottom=self.top.copy()
        return np.asarray(verts,float),np.asarray(faces,int)

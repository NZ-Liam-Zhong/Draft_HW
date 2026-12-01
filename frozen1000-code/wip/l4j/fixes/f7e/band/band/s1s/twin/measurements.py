"""Read-only success measurements for a band around disconnected cardstock leaves.

A loop merely near a stack is not bound. Require enclosure of every leaf,
placement within the length of the stack and positive elastic strain.
The task.json mechanism_state adapter calls band_state(sim, a, b).
"""
import numpy as np
from robosimstudio_materials.rod.band import encircles, loop_winding

def leaf_components(sim,name):
    ids=np.asarray(sim[name].entity.particles,dtype=int)
    index={int(g):i for i,g in enumerate(ids)}
    parent=np.arange(len(ids))
    def find(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    for tri in sim.model.tri_indices.numpy():
        if int(tri[0]) in index:
            a,b,c=[index[int(v)] for v in tri]
            parent[find(b)]=find(a);parent[find(c)]=find(a)
    groups={}
    for i in range(len(ids)):groups.setdefault(find(i),[]).append(i)
    return [np.asarray(v,dtype=int) for v in groups.values()]

def band_metrics(sim,band_name='elastic_band',tag_name='loose_half_a'):
    sim.sync()
    p=np.asarray(sim[band_name].particle_q,float)
    q=np.asarray(sim[tag_name].particle_q,float)
    spec=sim[band_name].entity.spec
    natural=spec.length*getattr(spec,'rest_scale',1.0)
    length=float(np.linalg.norm(np.diff(p,axis=0),axis=1).sum())
    # The paper leaves' long axes are their principal directions; they may rotate freely.
    enclosed=[];turns=[]
    for ids in leaf_components(sim,tag_name):
        pts=q[ids];centre=pts.mean(axis=0)
        _,_,vt=np.linalg.svd(pts-centre,full_matrices=False)
        axis=vt[0];projection=(pts-centre)@axis
        lo,hi=float(projection.min()),float(projection.max())
        root=centre+axis*lo
        enclosed.append(encircles(p,root,axis,hi-lo))
        turns.append(abs(loop_winding(p,root,axis)))
    fraction=float(np.mean(enclosed)) if enclosed else 0.0
    strain=length/natural-1.0
    return {'state':'bound' if fraction>=.999 and strain>=.003 else 'loose',
            'enclosed_fraction':fraction,'leaf_count':len(enclosed),
            'minimum_winding':min(turns,default=0.0),
            'length_m':length,'natural_length_m':natural,'strain':strain}

def band_state(sim,a='elastic_band',b='loose_half_a'):
    return band_metrics(sim,a,b)['state']

def centroid(sim,name):
    ref=sim[name]
    try:return np.asarray(ref.particle_q,float).mean(axis=0)
    except (AttributeError,TypeError,ValueError):return np.asarray(ref.position,float)

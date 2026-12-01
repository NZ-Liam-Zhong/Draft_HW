"""The shipped SuperDex bag shell, shaped around the packaged hardware at rest."""
import numpy as np
import robosimstudio as rss
from robosimstudio_materials.bag import EntityBagSuperdex

@rss.register_entity('hardware_pouch')
@rss.register_entity('hardware_pouch', engine='superdex')
class HardwarePouch(EntityBagSuperdex):
    def surface(self):
        v, f = super().surface()
        # Same sewn topology as rss.bag; domed upper layer and a flat lower layer.
        top = np.setdiff1d(np.unique(self.top), np.unique(self.bottom))
        bottom = np.unique(self.bottom)
        v[bottom, 2] = 0.0
        u = np.clip((v[top,0] / self.spec.size[0] + .5), 0, 1)
        w = np.clip((v[top,1] / self.spec.size[1] + .5), 0, 1)
        v[top,2] = .004 + .030 * np.sin(np.pi*u) * np.sin(np.pi*w)
        return v, f

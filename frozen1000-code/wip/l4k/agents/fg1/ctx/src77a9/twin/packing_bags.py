"""Authored resting pocket shapes; physics and seal node layout remain rss.bag's."""
import numpy as np
from robosimstudio.scene.registry import register_entity
from robosimstudio_materials.bag import EntityBagSuperdex

@register_entity("packing_bag")
@register_entity("packing_bag", engine="superdex")
class EntityPackingBag(EntityBagSuperdex):
    def surface(self):
        vertices, faces = super().surface()
        nx, ny = self.spec.cells
        filled = self.spec.name == "bag_initial" or self.spec.name.startswith("packed_")
        # A flat lower film supported by the tray; the upper film has room for soft contents.
        vertices[self.bottom.reshape(-1), 2] = 0.0
        for i in range(1, nx + 1):
            for j in range(1, ny):
                cross = min(j / 2, (ny - j) / 2, 1.0)
                along = min(i / 2, max((nx - i) / 2, 0.0), 1.0)
                vertices[self.top[i,j], 2] = cross * (0.004 + (0.008 * along if filled else 0.0))
        for i in range(nx + 1, self.top.shape[0]):
            vertices[self.top[i], 2] += 0.002
        return vertices, faces

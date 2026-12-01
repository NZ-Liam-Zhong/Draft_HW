"""Keep this twin's path-tracer materials in a unique USD namespace.

Concurrent batch renders showed another scene's diffuse texture on this twin's
surfaces despite correct absolute asset paths in USD. Unique material paths
avoid the renderer cache alias; this changes no geometry or physics.
"""
import uuid
import robosimstudio.solvers.render.rtx as rtx

if not hasattr(rtx, '_caryx_material_library_original'):
    rtx._caryx_material_library_original = rtx._MaterialLibrary
Original = rtx._caryx_material_library_original
NAMESPACE = '/root/Materials_caryx_EM1_0956_' + uuid.uuid4().hex

class IsolatedMaterialLibrary(Original):
    def __init__(self,stage,root=NAMESPACE):
        super().__init__(stage,root=root)

rtx._MaterialLibrary = IsolatedMaterialLibrary

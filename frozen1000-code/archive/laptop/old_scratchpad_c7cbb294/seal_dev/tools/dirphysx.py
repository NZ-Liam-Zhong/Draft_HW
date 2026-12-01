import os
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
from omni.physx import get_physx_interface, get_physx_simulation_interface
import omni.physics.tensors as t
print("PHYSX", [m for m in dir(get_physx_interface()) if not m.startswith("_")])
print("SIM", [m for m in dir(get_physx_simulation_interface()) if not m.startswith("_")])
import omni.physx.bindings._physx as b
print("BIND", [m for m in dir(b) if "oint" in m or "orce" in m])
app.close()

import sys, types, numpy as np
sys.path.insert(0, sys.argv[1])
import importlib; ue = importlib.import_module("rss_isaac_export.usd_export")
import trimesh
tor = trimesh.creation.torus(major_radius=0.02, minor_radius=0.005)
E = ue.__dict__
cls = [v for v in E.values() if isinstance(v, type) and hasattr(v, "_solid_contains")][0]
o = cls.__new__(cls)
o.shape_body = np.array([0, 1]); o.shape_type = np.array([E["_GEO"]["MESH"], E["_GEO"]["BOX"]])
o.shape_flags = np.array([E["_COLLIDE"]] * 2); o.shape_scale = np.array([[1,1,1],[.025,.05,.0005]])
o.shape_xf = np.array([[0,0,0,0,0,0,1]] * 2, float)
o.shape_source = [types.SimpleNamespace(vertices=tor.vertices, indices=tor.faces), None]
print("torus hole/ring/out:", o._solid_contains(0, np.array([[0,0,0],[0.02,0,0],[0.03,0,0]])))
print("box in/out:", o._solid_contains(1, np.array([[0,0,0.0004],[0,0,0.0006]])))

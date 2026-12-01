# rss_real2sim_pipeline

Tooling around an unmodified RoboSimStudio checkout (`/home/test/robosimstudio`, kept at `origin/main`).

## rss_isaac_export: RoboSimStudio twin → Isaac Sim USD

```bash
PY=/home/test/robosimstudio/.venv/bin/python
PYTHONPATH=/home/test/rss_real2sim_pipeline $PY -m rss_isaac_export <twin folder|scene.py> --out <bundle>
PYTHONPATH=/home/test/rss_real2sim_pipeline $PY -m rss_isaac_export.roundtrip <bundle>     # Newton re-import gate
<isaac python> /home/test/rss_real2sim_pipeline/rss_isaac_export/isaac_check.py <bundle>   # PhysX gate (RTX GPU host)
```

The scene is built exactly as the live page builds it (`run_scene_file`), settled 100 control steps
(`--settle`), and the compiled `newton.Model` is written at its current state.

Bundle: `scene.usda`, `textures/`, `manifest.json` (counts, articulations, joints, cameras, original body
poses, every approximation), `validation.json`, `roundtrip.json`, `isaac_check.json`.

| RoboSimStudio / Newton | USD / Isaac |
|---|---|
| bodies (mass, COM, inertia) | `RigidBodyAPI` + `MassAPI` (principal axes) |
| massless body outside a robot / inside one | kinematic / 1 g link |
| MuJoCo `gravcomp` on robot links | `physxRigidBody:disableGravity` |
| box, sphere, capsule, cylinder, cone, plane | analytic prims (Z axis) |
| convex mesh / mesh on moving body / static mesh | `convexHull` / `convexHull`, as MuJoCo collides it (`--mesh-approx`) / triangle mesh |
| visible-only shape / collide-only shape | no `CollisionAPI` / `purpose = guide` |
| friction, restitution | `UsdPhysics.MaterialAPI`, bound for purpose `physics` |
| revolute, prismatic (any axis) | joint frames rotated so the axis is X; limits (deg/m); PD drive (per-degree gains), target = controller target; `PhysicsJointStateAPI` = current q |
| fixed, ball, D6 | Fixed, Spherical, generic joint with `LimitAPI` locks |
| MuJoCo joint equality (gripper mimic) | mirrored drive on the follower (+ `PhysxMimicJointAPI` for revolute) |
| MuJoCo connect / weld equality | Spherical / Fixed joint, `excludeFromArticulation` |
| finishes, textures, scenery, lab lights, cameras | RoboSimStudio's own `UsdPreviewSurface` library, `_StageKit`, `UsdLux`, exact-intrinsics `UsdGeom.Camera` |
| static body (`static=True`: welded to the world, nothing attached) | static collider (no `RigidBodyAPI`) |
| cloth, bag, paper, tape (a surface) | `UsdGeom.Mesh` + `OmniPhysicsDeformableBodyAPI` + `OmniPhysicsSurfaceDeformableSimAPI`, surface deformable material (E, nu, density from 2D Lamé via thickness), small collision offsets, GPU dynamics |
| sponge, soft body (tetrahedra) | `UsdGeom.TetMesh` + `OmniPhysicsVolumeDeformableSimAPI`, deformable material (E, nu, density as given) |
| rope / cable (capsules on cable joints) | rigid capsules, no articulation; each cable joint a generic joint with translations locked and rotX/Y/Z spring drives at bend/twist stiffness |
| grain heap (`rss.heap`, Newton implicit MPM) | `UsdGeom.Points` + `NewtonPointsDeformableSimAPI`, material `NewtonMPMMaterialAPI` copied from `model.mpm`, `NewtonMPMSceneAPI` (voxel size) on the physics scene: Isaac's Newton backend runs it, PhysX ignores it |
| liquid, dough | visual-only point snapshot (listed in `manifest.unsupported`) |

Gates:
1. `validate` (pxr only): units, one physics scene, joint targets, finite transforms, local assets.
2. `roundtrip` (Newton's own UsdPhysics importer): stored joint states put every body within 2 mm of the
   original sim's pose, and 1 s under the stage's drives/gravity stays finite with < 2 cm drift.
3. `isaac_check` (Isaac Sim PhysX, RTX host): every rigid body parsed, start poses within 5 mm, 1.5 s rest
   finite with < 2 cm drift; every deformable simulated (its points move), finite, lowest point dropping < 5 cm.
   A scene of scenery and deformables only has no rigid bodies to settle and passes on its deformables. Rope and
   cable capsules may settle up to 5 cm.
4. `grain_check` (the Newton bundled in Isaac's env, `ModelBuilder.add_usd` + `SolverImplicitMPM`): every grain
   finite, < 1% below where its heap started, heap centroid moves < 2 cm in 2 s. Passes trivially without grains.

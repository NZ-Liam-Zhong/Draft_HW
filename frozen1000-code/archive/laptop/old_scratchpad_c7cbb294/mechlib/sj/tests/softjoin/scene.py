# Soft parts joined to rigid ones (rss.snap / rss.plug / rss.join with a deformable side):
#  * pad_snap:    a rubber pad (SuperDex sponge, volume) snapped on a cap, built snapped
#  * spare_snap:  a spare pad lying on the table, built separate, mated on cap2's top (a gasket fitted by the task)
#  * cord_plug:   a cord (SuperDex rod) whose last two nodes are plugged into a port, built plugged
#  * ribbon_join: a ribbon (SuperDex cloth sheet) joined on the port's top (a join never re-forms)
# physics: rigid on MuJoCo, sponge / cloth / rod on SuperDex (the rod fed back).
import robosimstudio as rss

physics = rss.SEAL_500HZ.with_backend("rod", rss.backend("superdex", substeps=2, feedback_dv_max=20.0))
scene = rss.Scene(cell="void", physics=physics)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.35, 0.3, 0.02)))
scene.add(rss.box(name="cap", half=(0.02, 0.02, 0.01), at=(0.0, 0.0, 0.01), mass=0.3))
scene.add(rss.sponge(name="pad", size=(0.03, 0.03, 0.006), cells=(6, 6, 2), at=(0.0, 0.0, 0.0205)))
scene.add(rss.snap("pad_snap", "cap", "pad", break_force=1.0, rot_tol=0.2))
scene.add(rss.box(name="cap2", half=(0.02, 0.02, 0.01), at=(0.0, -0.12, 0.01), mass=0.3))
scene.add(rss.sponge(name="spare", size=(0.03, 0.03, 0.006), cells=(6, 6, 2), at=(-0.12, -0.12, 0.0005)))
scene.add(rss.snap("spare_snap", "cap2", "spare", break_force=1.0, rot_tol=0.2, state="separate",
                   mated=(0.0, 0.0, 0.0135, 0.0, 0.0, 0.0, 1.0)))
scene.add(rss.box(name="port", half=(0.03, 0.02, 0.01), at=(0.15, 0.08, 0.01), mass=0.3))
scene.add(rss.rod(name="cord", length=0.12, radius=0.002, at=(0.0, 0.08, 0.002), along=(1.0, 0.0, 0.0), segments=24))
scene.add(rss.plug("cord_plug", "cord", "port", break_force=2.0, nodes=(-2, -1), insert_axis=(-1.0, 0.0, 0.0),
                   rot_tol=0.3))
scene.add(rss.sheet(name="ribbon", size=(0.04, 0.02), cells=(4, 2), at=(0.13, 0.07, 0.0215)))
scene.add(rss.join("ribbon_join", "port", "ribbon", break_force=0.5))

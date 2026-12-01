PREVIOUS ATTEMPTS (cross-machine rebuild, user-approved 2026-11-06; brief corrected 2026-11-07). This clip was
built before by another pipeline (the older EgoInfinity packager) and is in evaluation cohort eval_4 as GX011440_ca0ba802db9d.
You build it fresh.

What went wrong there: the packager's deformable conversion failed (converted) and it
fell back to RIGID bodies for a list of objects. That list mixes genuinely soft things with things that are hard in
reality, so do NOT treat the whole list as soft.

(a) REALLY SOFT -- build these as real soft bodies of the right kind (cloth for sheets, film, fabric, towels, tissue,
wrap and labels; paper/card as thin cloth with suitable bending stiffness; bags, sacks and pouches as rss.bag; strings,
cords, cables, rubber bands and loops as rods/ropes; foam pads/inserts and silicone molds/trays as soft bodies that keep
their real shape) and make them pass the Isaac check (isaac_try_c.sh) as soft bodies:
(none -- every object in the old list is rigid in reality; build the soft things the video shows, if any, as soft)
Never turn one of these into a rigid, static, fixed or kinematic body to get past a gate, and never delete it. If one
truly cannot be made to pass as a soft body, say so plainly in REPORT.md instead of shipping it rigid.

(b) RIGID IN REALITY -- these were in the old list too, but they are hard objects (plastic housings and parts, tools,
cups, bottles, containers, bins, boxes, metal/wood/ceramic parts, machines) and MUST stay rigid (or articulated where
they have hinges/joints):
metal_bracket_001, metal_bracket_002, metal_bracket_003, metal_bracket_004, metal_bracket_005, metal_bracket_006, metal_bracket_007, metal_bracket_008, metal_bracket_009, metal_bracket_010, metal_bracket_011, metal_bracket_012, metal_bracket_013, metal_bracket_014, metal_bracket_015
Never make a rigid object soft: no rss.sponge / soft block / cloth / paper / bag on any of them. (An earlier build
turned a hard molded plastic housing into a soft foam block, which showed as a white slab -- that is wrong.)

(c) MATCH THE VIDEO'S SHAPES AND LOOK. A crumpled tissue is crumpled (a wadded, irregular lump), not a flat sheet; a
bunched or rolled towel is bunched or rolled; a stack is a stack; a bag that is full is full. Colours, prints and
textures should match the clip. Use the comparison images (run/cmp_*_beside.png) to check every object's shape and
appearance against the video, not only the physics checks.

(d) TILED RENDERER NOTE (machines C and E render with Newton's tiled tracer, robosimstudio solvers/render/tiled.py):
that tracer draws every deformable -- cloth, paper, bags, soft bodies (one shared soft triangle mesh) and particle
ropes -- without looking up any colour or texture, so they come out plain white there whatever the scene states
(robosimstudio core/render/palette.py says so; only rigid shapes and capsule-chain rods get their colour). So on C and E
a white soft body in the render does NOT mean its colour or texture is missing: do not "fix" it, do not drop it, and do
not replace it with a rigid stand-in to get colour. Check colour and texture in scene.py (the material/texture you set),
and check its shape by geometry (vertex positions, extents, the silhouette in the comparison image).

The clip you get is seconds 0.25-19.00 of the original video (the earlier task's window).

The task (from the earlier package's task definition):
Transfer metal brackets from the pink basket into the clear plastic bag.
Success: The target metal brackets are moved from the pink basket and placed inside the clear plastic bag.
What the camera wearer does: The camera wearer transfers multiple metal brackets from a pink basket into a clear plastic bag in batches. For the robot benchmark, this multi-object batch transfer is adapted into sequential single-object pick-and-place operations.

Objects in that task definition:
- metal_brackets: Small silver metal brackets with holes (role target, rigid) -- Small rigid metal parts resting in a pile, clinking against each other when grasped and dropped.
- pink_basket: Pink perforated plastic basket containing metal brackets and wrapped items (role source, rigid) -- Stationary rigid container resting on the workbench.
- plastic_bag: Clear open plastic bag partially filled with metal brackets (role destination, cloth) -- Deformable thin plastic bag whose opening shifts and crinkles as brackets are inserted.
- workbench: Dark wooden workbench with 'DURAPLEX' printed on the surface (role support, rigid) -- Static horizontal support surface.


Lessons from scenes that failed the gates before (apply them while building, not after):
- Isaac needs about 1 mm between touching soft pieces. The construction settle re-packs soft layers to the solver's own
  contact distance, so spacing goes in the contact settings (VBD particle_self_contact_radius ~1.1 mm, margin ~1.5x,
  layer pitch to match), not only in authored positions.
- Soft meshes made of long sliver triangles or very fine triangles (edges under ~1 mm) get crushed and thrown: use
  coarse, evenly shaped meshes (edges of ~1.5 mm or more).
- Rigid parts end up slightly inside cloth after the settle and are pushed out in Isaac; a shape that can roll then
  rolls away. Model the part as it really is (a bolt with its head, a flat-sided part) so it rests stably.
- Stacks and bundles authored too close interleave: give them real clearance. Nothing may start inside another thing.
- A part balanced on an edge or a point tips over: rest it the way the clip shows it resting.
- Never fix motion by making a free thing static, fixed or kinematic, or by deleting it.
- Run ./ctl check and the Isaac check (isaac_try_c.sh) on each group of things as you place it, not only at the end.

(This brief is also in PREVIOUS_ATTEMPTS.md in your folder.)
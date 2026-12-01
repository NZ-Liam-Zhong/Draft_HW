PREVIOUS ATTEMPTS (benchmark rebuild, user-approved 2026-11-13). This clip is benchmark scene eval_4 / 2243fac5e9504ab19699adf036ee6e56.
It was built before by the older EgoInfinity packager; its bags were flat cloth, so the task could not be completed in
simulation. You build it fresh as an RSS twin. The scene ID stays the same: this is the SAME task.

THE TASK (keep it exactly; task.json "instruction" must be this sentence, unchanged):
Fill three small clear plastic bags with batches of colorful plastic clips from the pile on the mat and place the filled bags into the white plastic bin.

Original success conditions (ALL must be in task.json as measured checks; only trivial threshold tweaks allowed):
- clip_batch_1 is inside bag_1, clip_batch_2 is inside bag_2, and clip_batch_3 is inside bag_3.
- bag_1, bag_2, and bag_3 are all resting inside white_bin.

Original failure conditions:
- Fewer than three bags (bag_1, bag_2, bag_3) are filled with their respective clip batches (clip_batch_1, clip_batch_2, clip_batch_3) from clip_pile.
- Any of bag_1, bag_2, or bag_3 is left on table_mat, on empty_bag_pile, or outside white_bin.
- Any of clip_batch_1, clip_batch_2, or clip_batch_3 spills out of its bag onto table_mat or directly into white_bin loose.

What the person does (original stages):
- Transfer clip_batch_1 from clip_pile into bag_1. (From 00:00.000 to 00:17.000, the camera wearer holds bag_1 open above clip_pile and stuffs multiple handfuls of clips (clip_batch_1) into bag_1.)
- Place filled bag_1 into white_bin. (From 00:17.250 to 00:20.500, the camera wearer moves filled bag_1 into white_bin.)
- Retrieve bag_2 from empty_bag_pile and transfer clip_batch_2 from clip_pile into bag_2. (From 00:21.000 to 00:43.000, the camera wearer picks bag_2 from empty_bag_pile, opens it, and stuffs handfuls of clips (clip_batch_2) from clip_pile into bag_2.)
- Place filled bag_2 into white_bin. (From 00:43.250 to 00:46.250, the camera wearer places filled bag_2 into white_bin.)
- Retrieve bag_3 from empty_bag_pile and transfer clip_batch_3 from clip_pile into bag_3. (From 00:46.750 to 01:05.000, the camera wearer picks bag_3 from empty_bag_pile, opens it, and stuffs handfuls of clips (clip_batch_3) from clip_pile into bag_3.)
- Place filled bag_3 into white_bin. (From 01:05.250 to 01:07.750, the camera wearer places filled bag_3 into white_bin.)

MECHANISM / MATERIAL REQUIRED (user-approved 2026-11-13; model what the task needs, no voter-only checks):
- The three small clear plastic bags are real film pouches: `rss.bag(...)` with an OPEN POCKET (two walls joined at the
  sides and bottom, the mouth open, a real inner volume as the clip shows), NOT flat cloth sheets. The earlier package
  had flat cloth bags, so clips could not be posed inside them -- that is why it is rebuilt. There is no seal in this task.
- Each clip batch is the loose rigid clips the person drops into one bag (count and colours from the clip), starting in
  the pile on the mat; the white bin is a rigid open container.
- FILM SOFT-CONTACT EXPORT: delivery exports this scene with the film soft-contact settings (rigid bodies near film are
  not depenetration-capped so they rest ON / IN the film instead of falling through; light parts in piles of 5+ touching
  bodies keep a 0.2 m/s cap; folded sheets keep their rest crease). The Isaac check runs on THAT export: keep about 1 mm
  between every clip and the film at the start, nothing interpenetrating a bag wall, stacked empty bags 1 mm apart.
- task.json success: measured `containment` of EVERY clip of batch k inside bag_k's pocket (a region in the bag's frame
  that spans its inner volume), and `containment` of each bag inside the white bin; plus the original conditions below.
  Nothing judged from text. Show the goal once on the page (clips in the open pockets, bags in the bin; it holds), reset.

Objects in the original task definition (build each as it really is; you may add what the clip shows):
- bag_1: clear plastic bag held at start, resting on top of clip_pile with open mouth facing clip_batch_1 (plastic_bag, cloth)
- bag_2: second clear plastic bag from stack resting on empty_bag_pile (plastic_bag, cloth)
- bag_3: third clear plastic bag from stack resting on empty_bag_pile (plastic_bag, cloth)
- clip_batch_1: first batch of colorful plastic clips resting on clip_pile (plastic_clips_batch, rigid)
- clip_batch_2: second batch of colorful plastic clips resting on clip_pile (plastic_clips_batch, rigid)
- clip_batch_3: third batch of colorful plastic clips resting on clip_pile (plastic_clips_batch, rigid)
- clip_pile: central pile of colorful plastic clips resting on table_mat (plastic_clips_heap, rigid)
- empty_bag_pile: stack of empty clear plastic bags resting on right side of table_mat (plastic_bag_stack, cloth)
- white_bin: white plastic storage bin holding packed bags with open hollow interior (storage_bin, rigid)
- table_mat: floral patterned work mat resting on work table (work_mat, rigid)
- packed_bags_in_bin: previously filled clear plastic bags arranged in rows inside white_bin, leaving front-left receiving slot open (packed_bags_context, rigid)
- work_table: stationary work table with red cloth trim supporting the floral mat and cardboard sheet (furniture, rigid)
- cardboard_box_sheet: flattened brown cardboard box sheet on the right side of the work table (packaging_material, rigid)
- white_cable: white power/USB cord resting along the left side of the table (cable, rigid)
- left_foam_wall: grey diamond-tread interlocking EVA foam mat standing on the left side of workspace (wall_panel, rigid)
- right_foam_wall: grey diamond-tread EVA foam mat panel at far right corner (wall_panel, rigid)
- back_wall: light blue painted room wall behind the work table (room_structure, rigid)
- floor: flat room floor supporting the table and robot base (room_structure, rigid)

The clip is seconds 0.00-67.80 of the original video (the task's window).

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
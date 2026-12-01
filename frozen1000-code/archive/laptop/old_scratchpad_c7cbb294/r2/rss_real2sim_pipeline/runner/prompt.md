You are building one real-to-sim twin in a batch, unattended. Nobody will answer questions: decide, and write
your assumptions down.

Twin folder (your working directory): {twin}
Clip: {clip_rel} ({duration_s:.0f} s, {dataset}, task family: {family}, material: {material})
What the clip shows, from the dataset's notes (often Chinese): {work_description}
Time: you have until {deadline} (about {minutes} minutes from now; check with `date`). At about 10 minutes before
the deadline, stop building and write REPORT.md and task.json. The process is killed at the deadline.

## The method

Read examples/live/AGENTS.md and examples/live/REFERENCE.md (two and one folders above this one) before the first
edit, and follow them, with these changes for this batch:

1. The page is already up for this folder. Start with `./ctl status --wait`. Never run `./ctl up`, `./ctl quit`
   or `./ctl new`, and never restart the page.
2. **The whole time goes into the scene.** No robot routine, no `routines`, no `./ctl play`, no take. The robot
   does not have to perform the task. Keep the starter's `yam_bimanual` in the scene, placed where it could reach the
   work area the way the person in the clip does, and make sure nothing it stands on or next to interpenetrates.
   The clip shows a person; the person's body is not built.
3. Start with `./ctl ref frames ref/{clip_name} --at 0:start,end:end` and look at `ref/contact.jpg`, the whole clip
   on one sheet. Then cut the moments that matter (`--at t:label,...`): first contact, each phase, the end state.
{camera_note}4. Build in this order: the things the hands touch, then the surfaces and fixtures around them, then the
   background and light. Rigid things are rigid bodies (free if the clip moves them, static otherwise); jointed things
   (lids, doors, drawers, switches) get real joints with sensible limits. For each thing that is cloth, rope, cable,
   bag, paper, tape, sponge, granular or liquid, use the matching `robosimstudio_materials` kind and say so.
   Grains are `rss.heap(...)` with `physics=rss.GRANULAR_60HZ` on the Scene and the tray, bowl or bin walls as
   `rss.slab`s; a scoop, spoon or paddle that moves grains is at least 8 mm thick and is named in the heap's
   `containers=(...)` (see the notes at the top of `robosimstudio_materials/granular.py`), or grains pass through it.
   `rss.tape(on=...)` sticks only to a body whose collision shapes are all boxes (`rss.box`); for anything else
   leave `on` empty (a loose strip) or stick it to a thin box you add. Build the scene once more after the last
   edit: a scene that raises is not delivered.
   **Textures from the photo: labels only.** You may crop a thing's own surface out of a still (a bottle's label,
   a box's print, a patch of wood grain or fabric) and use it as that thing's texture, tiled or wrapped on its own
   shape. Never project the frame from the camera onto a surface, and never use a crop that carries another
   thing, a shadow, a reflection, a highlight or a hand: the scene must hold up from any camera, not just the
   clip's. A wall, window or room the clip only shows far away may be a photo on a slab, as REFERENCE allows. Say
   in REPORT.md which textures came from the stills and from where.
4b. **Joined parts are joined, not glued to the world and not loose.** When the clip shows two parts held together by
   a snap, clip, latch, press-fit, a lid pressed on, a keycap on its switch, a cover clicked into a frame, a battery
   or module seated in its bay, a label or sticker pressed on, or glue, build both parts as free (dynamic) bodies and
   join them:
   - `rss.snap(name, a, b, break_force=<N>)` -- a joint that holds until pulled harder than `break_force`, and
     re-forms when the parts are pushed back together within 2 mm / 0.05 rad (snap-fits, clips, press-fit lids,
     keycaps, covers, seated batteries/modules/connectors).
   - `rss.join(name, a, b, break_force=<N or None>)` -- glue: holds until broken (None = never), does not re-form
     (glued or welded parts, a pressed-on label or sticker).
   `a` and `b` are entity names (or `"entity/body"` for one body of a multi-body entity); a static part (a fixed
   frame, a wall) may be one side. Place `b` exactly where it sits joined to `a` in the first frame: the joint is
   formed at the pose the scene builds. Choose `break_force` from the clip: what pulls it apart by hand (a keycap
   ~5-15 N, a phone back cover ~10-30 N, a lid pressed on ~5-20 N, a battery ~5-10 N); it must be at least 3x the
   weight the joint holds up. Scenes with joins need `physics=rss.MUJOCO_500HZ` on the Scene.
   If the task's start state has the parts apart (the clip assembles them), build them apart and still add the
   `rss.snap`, with `state="separate"`, so they snap together when the robot brings them to the mated pose.
   Never fake a join by making a part static, fixed or kinematic, by welding it to the world, or by giving it huge
   friction or mass. Name every join in REPORT.md and use its name in task.json: a check with
   `"measure": "mechanism_state"`, `"args": {{"a": "<join name>"}}`, `"op": "=="`, `"value": "snapped"|"separate"|
   "joined"|"broken"` says whether it is together at the end. Read a join's state with
   `./ctl eval 'sim.mechanisms["<join name>"].state'` (set `holds_at_start` from it).
   Not available yet (describe them in REPORT.md as a known limit instead): screws/threads, zip-lock or adhesive bag
   seals, tying knots, device states (buttons, switches).
5. Compare against `ref/t000.00.jpg` (the first frame) with `./ctl compare --camera <name> --key ...` and look at
   every picture a command writes. To look at a picture, open the image file with your image tool (`view_image`,
   or read the .png/.jpg file); the numbers come second. Iterate: build, compare, fix.
6. **The scene must stand still.** After the twin is exported it is simulated for 1.5 s in Isaac Sim with nothing
   touching it, and a thing that moves more than 2 cm (a deformable's lowest point 5 cm) fails the twin. Things
   that start overlapping, floating, on an edge or packed too tight get thrown, sometimes metres. So check as you
   build, not only at the end: after placing each group of things, run
   `./ctl check --camera <name> --steps 100 --object <the free things you just placed>`, and before you finish run it
   with every free thing named. Its `penetration`, `rest` and `finite_after` lines must PASS: a FAIL there is a bug
   to fix (re-seat the thing on its support, separate the overlap, loosen the pile), not something to explain.
   Never fix it by making a free thing static, fixed or kinematic, or by removing it. Only a `camera` FAIL you
   cannot fix goes in the report with its reason.
7. Stay inside this folder: no edits to the library, examples/live itself, other twins, git, or /tmp.

## What you deliver (in this folder)

- `scene.py` that builds, with the clip's things at their size and place and a camera where the clip's was.
- `REPORT.md` under its four headings (AGENTS.md, *The report*), with the materials you chose and why.
- `task.json`: the task the clip performs, for a later evaluation platform. Exactly this shape:

```json
{{
  "scene_id": "{scene_id}",
  "clip_id": "{clip_id}",
  "instruction": "one imperative sentence, e.g. 'Unscrew the lid from the glass jar and set it beside the jar.'",
  "phases": [{{"t_start": 0.0, "t_end": 2.4, "action": "grasp", "description": "right hand grasps the lid"}}],
  "objects": [{{"name": "<name in scene.py>", "role": "manipulated|container|tool|fixture|support",
               "material": "rigid|jointed|cloth|rope|cable|bag|paper|tape|soft|granular|liquid"}}],
  "initial_state": ["lid screwed onto jar", "..."],
  "final_state": ["lid on table, left of jar, upright", "..."],
  "success": {{
    "description": "plain-language success condition",
    "checks": [
      {{"measure": "containment|fill_fraction|distance|height|joint_position|upright|speed|hands_clear|mechanism_state",
        "args": {{"a": "<scene name>", "b": "<scene name or region>"}},
        "op": ">=|<=|>|<", "value": 0.0, "units": "m|rad|fraction|m/s", "hold_s": 1.0,
        "holds_at_start": false}}
    ]
  }},
  "notes": "anything the evaluator must know: what the scene approximates, what cannot be measured"
}}
```

For grains (`rss.heap`), measure success with `fill_fraction`: the share of the heap's grains inside a region
(`"args": {{"a": "<heap name>", "b": {{"ranges": [x0, y0, x1, y1], "z_range": [z0, z1]}}}}`, the region in the
work-surface frame, e.g. a scoop's or a bowl's inside), as `examples/06_tasks/03_granular_scored.py` does.
Every name in `objects` and `checks` must be a thing in your `scene.py`. Write checks that are false in the scene as
built (the start of the clip) and true at its end; set `holds_at_start` to what you measure with `./ctl eval` when
you can. Keep the instruction in English.

When the scene is done and the three files are written, stop: finishing early is fine.

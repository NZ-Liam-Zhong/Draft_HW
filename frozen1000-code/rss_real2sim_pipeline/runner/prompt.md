You are building one real-to-sim twin in a batch, unattended. Nobody will answer questions: decide, and write
your assumptions down.

Twin folder (your working directory): {twin}
Clip: {clip_rel} ({duration_s:.0f} s, {dataset}, task family: {family}, material: {material})
What the clip shows, from the dataset's notes (often Chinese): {work_description}
Time: you have until {deadline} (about {minutes} minutes from now; check with `date`). At about 10 minutes before
the deadline, stop building and write REPORT.md and task.json. The process is killed at the deadline.
Write a FIRST complete task.json and a short REPORT.md as soon as the scene first builds (within your first ~20
minutes), then keep them updated as you work: a session cut off at the deadline without task.json delivers an
unusable scene, however good the rest is.

## The method

Read examples/live/AGENTS.md and examples/live/REFERENCE.md (two and one folders above this one) before the first
edit, and follow them, with these changes for this batch:

1. The page is already up for this folder. Start with `./ctl status --wait`. Never run `./ctl quit` or `./ctl new`,
   and never restart a page that is up (busy rebuilding or rendering is up: wait with `./ctl status --wait`). Only if
   the page has CRASHED (`./ctl status` says there is no server, or a command fails because the server is gone),
   bring it back on its own port: `./ctl up --port $(cat .page_port) --timeout 600`, then `./ctl status --wait`, and
   carry on with the live checks and comparisons; at most twice per session. If it crashed because of something in
   scene.py (a native crash while building), fix that first. Say in REPORT.md under "## Page restarts" when and why.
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
   Cables (`rss.rod`) in such a scene stay on MuJoCo with the parts (do not route `"rod"` to vbd); a cable fixed
   to a part (a cord moulded into a charger or plug, a lead soldered to a board) is
   `rss.rod(..., attach=(("start", "<part>"),))` (or `"end"`), and an end plugged into a wall or fixture is
   `anchors=("end",)`; that part may then carry its own snap, plug or screw.
   If the task's start state has the parts apart (the clip assembles them), build them apart and still add the
   `rss.snap` with `state="separate"` and `mated=(x, y, z, qx, qy, qz, qw)`: where `b` sits when
   joined, as `b`'s pose in `a`'s body frame (from the clip's end state and the parts' sizes). Without `mated`
   the joint forms where the parts stand as built, apart. Never build the sim in scene.py to patch it instead.
   Join only what the task operates: a part the clip snaps on, pulls off, presses in or opens gets a mechanism;
   parts that stay together the whole clip stay as they are (do not snap every pin, clip, panel or key of an
   assembly -- a scene with dozens of joins is fragile: each is a stiff joint, and a light part pushed by a neighbour
   at the start slips or breaks loose). More than ~10 joins in one scene needs a reason in REPORT.md.
   A joined part must not overlap anything at the start (run `./ctl check --object <both parts and their
   neighbours>`; penetration must PASS), and a join that holds through the task gets `break_force` at least
   max(5x the weight it holds, 2 N): the first contacts push harder than the weight alone.
   Never fake a join by making a part static, fixed or kinematic, by welding it to the world, or by giving it huge
   friction or mass. Name every join in REPORT.md and use its name in task.json: a check with
   `"measure": "mechanism_state"`, `"args": {{"a": "<join name>"}}`, `"op": "=="`, `"value": "snapped"|"separate"|
   "joined"|"broken"|"seated"|"threaded"|"loose"|"closed"|"open"|"stuck"|"peeled"` says whether it is together at the end.
   **Screws, bolts and screw caps** (a jar's lid, a bottle cap, a bolt in a threaded hole): build the part as a
   free body where it sits screwed in, and add `rss.screw(name, part, into, pitch=<m per turn>,
   thread_len=<m>, crack_torque=<N m>)`. States: `"seated"` (screwed home), `"threaded"` (on its thread: turning
   it moves it along the axis by `pitch` a turn) and `"loose"` (off). A loosening twist past `crack_torque` cracks a
   seated screw; turned out past `thread_len` it comes free; a loose part brought back onto the axis at the thread
   entry engages again and turned in it seats. `axis` (in `into`'s frame, pointing out of the hole) defaults to the
   part's own +z as built: give it when that is not the screw axis. Typical: a jar lid pitch 3-4 mm, thread_len
   4-8 mm (1-2 turns), crack_torque 0.3-1.5 N m; a bottle cap pitch 2.5-3.5 mm, 0.2-0.6 N m; an M3-M6 screw pitch
   0.5-1 mm, thread_len its engaged length, 0.2-3 N m. If the clip starts with it off, build it loose with
   `state="loose"` and place it beside the jar; if it starts part-way on, `state="threaded", travel=<m out>`.
   **Bag seals** (a zip-lock or press-seal bag, a pouch's adhesive flap, a mailer's strip): the bag is
   `rss.bag(...)`; add `rss.seal(name, bag, break_force=<N per point>, points=3)`. States `"closed"` / `"open"`:
   pulled apart past `break_force` at a point the mouth peels open there; pressed back together it closes. Build
   the mouth as it is in the first frame (`state="open"` for an open bag: pressed together as built, it closes).
   break_force per point ~1-3 N for a zip-lock, ~0.5-1.5 N for a press seal. A bag that holds a RIGID object while
   sealed: check rest carefully -- if the object falls through the bag or is thrown out, leave the seal out, keep
   the bag, and say so in REPORT.md as a known limit (soft contents -- paper, cloth, other bags -- are fine).
   **Labels, stickers and tape stuck on something**: the label is a thin sheet (`rss.sheet(...)`, paper); add
   `rss.stick(name, sheet, on=<body>, break_force=<N per bond>)`: every node of the sheet within a few mm of the
   body's surface is bonded to it, each bond lets go past `break_force` (a peel goes bond by bond), and the stick is
   `"stuck"` until none hold (`"peeled"`). break_force per bond ~0.02-0.1 N for a paper label. Scenes with a stick
   or a seal need the sheet or bag on SuperDex: `physics=rss.SEAL_500HZ`.
   A label, sticker or tape piece that starts AWAY from what it goes on (on its backing strip, in a roll, on the
   table) and is pressed on in the clip, or one peeled and pressed back: `rss.stick(name, sheet, on=<body>,
   break_force=..., state="peeled", restick=True)` keeps the adhesive live -- a sheet node bonds where it is
   pressed within ~1 mm of the body (after it has been ~8 mm away since it last let go), so it sticks when carried
   over and pressed on, peels bond by bond, and sticks again. The task checks it with the same mechanism_state
   measure (value "stuck"; the start state is peeled, so the check does not hold at the start). Needs the sheet
   on SuperDex (rss.sheet with physics=rss.SEAL_500HZ); VBD rss.tape / rss.paper cannot. A sheet built stuck is
   laid where it RESTS on the body, never hovering above it.
   **A snap, join or plug with a SOFT part** (a rubber gasket on a cap, an O-ring on a connector, a foam liner in a
   case, a membrane seated in a frame, a cord's or ribbon cable's connector end in its port): use the same calls,
   `rss.snap` / `rss.join` / `rss.plug`, with the soft part (a SuperDex sponge or soft body, `rss.sheet` cloth, or an
   `rss.rod` cord or band) and a rigid body; the library sees which side is soft. A patch of the soft part's nodes is
   held at its place on the rigid part (its nodes within ~3 mm of the rigid surface, or the ones named with `nodes=`;
   negative counts from the end, so a cord's plug end is `nodes=(-2, -1)`); `break_force` is the patch's total pull
   off; a snap or plug brought back re-forms, a join does not. States and the mechanism_state checks are the usual
   ones (snapped/separate, plugged/unplugged, joined/broken). Built apart: give `mated`, the soft part's pose in the
   rigid part's frame when fitted (a soft part's pose is the centroid of its nodes, with world axes). Built joined:
   lay it where it rests on the rigid part. break_force: 5 N for an O-ring or gasket (a stretched one already pushes
   ~2-3 N at rest), 5-10 N for a cord connector, 1-3 N for a ribbon cable. The soft part must be on SuperDex
   (sponges and soft bodies under rss.GENERIC / rss.BAG_60HZ / rss.SEAL_500HZ, sheets and cloth under
   rss.SEAL_500HZ, a rod with .with_backend("rod", rss.backend("superdex", substeps=2))); one routed to VBD must be
   moved to SuperDex and the scene re-checked at rest. Do not switch the scene to MuJoCo for this. Not modelled: two
   soft parts joined to each other, and clips on paper or tape -- leave those out and say so in REPORT.md.

   **Connectors in their ports** (a USB / charger plug in a phone or laptop, a phone's flex (ribbon) cable on its
   mainboard connector, a battery connector): build the plug as a free body seated where it sits and join it with
   `rss.plug(name, plug, socket, break_force=<N>, insert_axis=(x, y, z))` -- a snap whose states are
   `"plugged"` / `"unplugged"`: pulled out past `break_force` it is unplugged, pushed back home it is plugged
   again. `insert_axis` is the direction the plug comes OUT of the port, in the socket's own frame (a port on the
   socket's +x side: `(1, 0, 0)`); with it the plug only re-seats lined up on that axis. Leave it out for a
   connector pressed straight down onto its pad (a flex cable's connector: it lifts off +z, and any approach
   within 2 mm re-seats it). `break_force`: a USB-C plug ~10-20 N, micro-USB ~5-10 N, a flex connector ~1-3 N, a
   battery connector ~5-10 N; at least 3x the plug's weight. Build the plug touching the socket, not overlapping
   it (the port is not modelled as a hole). If the clip starts with it out, build it apart with
   `state="unplugged"` and `mated=(x, y, z, qx, qy, qz, qw)` (where it sits plugged, in the socket's frame).

   **Device controls** (a printer's power or sleep key, a machine's start / clamp button, a two-hand press's
   buttons, a copier's keys, a drill press's on/off lever): build the button's cap (or the lever) as its own small
   free body (`rss.box` / `rss.cylinder`, a few grams) where it stands at rest, on a STATIC device body, and add:
   - `rss.button(name, cap, on=<device>, travel=<m>, press_force=<N>)` -- a real slide with a spring: pushed in
     past 60 % of `travel` it is `"pressed"`, let out it is `"released"`. A push-on push-off key (a printer's
     power key, a latching e-stop or mushroom button) is `latch=True`: each press toggles `"off"` / `"on"`.
     `axis` is the way it is pushed in, in the cap's own frame (default `(0, 0, -1)`: pressed down; a key on a
     front panel facing -y is pushed along +y: `axis=(0, 1, 0)`). Name the states the task speaks of with
     `states=("idle", "clamping")` if `released`/`pressed` reads wrong. Travel: a tactile key 0.3-1 mm, a keyboard
     or printer key 2-4 mm, a machine's mushroom button 4-6 mm. Press force: a tactile key 1.5-3 N, a printer key
     3-5 N, an industrial button 5-15 N. Two-hand presses: two buttons, and the task checks both are pressed.
   - `rss.switch(name, lever, on=<device>, throw=<rad>, flip_torque=<N m>, axis=<hinge>, pivot=<point>)` -- a
     toggle lever (or rocker) on a real hinge between two stops with an over-centre spring: pushed past centre it
     snaps to the other stop. Build it at the stop of its initial `state` (`"off"` default, or `"on"`). `axis` is
     the hinge in the lever's own frame, pointing so that a right-hand turn goes off -> on; `pivot` the hinge's
     point in the lever's frame (its root: for a lever standing up from the panel, `(0, 0, -half_height)`).
     Throw ~0.4-0.7 rad; flip torque: a panel toggle ~0.02-0.05 N m, a machine's lever switch ~0.1-0.5 N m.
   The device may be static (a machine, a printer, a wall panel; `on=None` is the world) or MOVE: a free body (a
   hand-held drill, a phone turned over, a speaker held up, a breaker carried in a batch) or a link of an
   articulated asset (`on="printer/panel"`); the cap's slide or the lever's hinge rides the device. The cap or
   lever is its own free part built where it rests on the device, never a link inside an asset (an asset's own
   key link stays as the asset built it). A moving device must be on MuJoCo. Never make the cap or lever static,
   kinematic or welded: the joint is the mechanism. The cap and lever pass into their device (their contacts with
   it are off), so place them on its surface, not inside it. Needs `physics=rss.MUJOCO_500HZ`.
   In task.json, check device states with the same measure: `"measure": "mechanism_state"`,
   `"args": {{"a": "<name>"}}`, `"op": "=="`, `"value": "pressed"|"released"|"on"|"off"|"plugged"|"unplugged"`
   (or the names given in `states=`). A momentary button is only `pressed` while held; a task that needs "the
   machine was started" uses a latching button or a switch.
   **A device's electronic state** (a printer's or copier's sleep / wake, energy-saver or moon key; a machine's
   standby / ready): the key is a control as above, and the STATE it switches is an `rss.latch`. It reads the key and
   moves nothing: each press (after the key has come back) steps it to its next state, and its screen's look follows.
   - the key is an `rss.button` (a cap on its slide; momentary, no `latch=True`):
     `rss.latch("printer_power", button="<button name>", screen="<display part>")`;
   - the key is an articulated asset's own joint (`sleep_button`, `wake_button_joint`, `energy_saver_press`):
     `rss.latch("printer_power", joint="<asset>/<joint>", press=<q>, screen=...)` -- `press` is the joint coordinate
     a press passes, signed the way the key moves when pushed in (m for a slide, rad for a hinge: about 60% of its
     travel, e.g. `press=.0018` on a 3 mm slide); give that joint a return spring (its `rss.JointSpec`
     `target_ke` at `q=0`) so it comes back;
   - a separate wake key and sleep key: `rss.latch("printer_power", sets={{"<wake button>": "awake", "<sleep button>":
     "asleep"}}, screen=...)`.
   States are `("asleep", "awake")`, starting asleep (`states=`, `initial=` to change). `screen` names the display:
   an entity (`"display"`), a body (`"printer/panel"`) or one shape of an asset (`"printer/panel/lcd"`). By default
   it is dark while asleep and as built when awake; `looks={{"awake": (r, g, b)}}` lights an unlit (dark) display
   instead -- build the display as it looks in the first frame. A dark colour on a textured screen blanks it.
   A wake-then-sleep task ends in the state it began in, so check it with its history, never with the final state
   alone: `{{"measure": "mechanism_state", "args": {{"a": "printer_power", "sequence": ["awake", "asleep"],
   "min_presses": 2}}, "op": "==", "value": "asleep", "holds_at_start": false}}` (`sim.mechanisms[name].reading(
   sequence=..., min_presses=...)` gives what it compares: `"pending"` until the presses happened). A task that
   only wakes it: `"value": "awake"`. No hand-written state helpers in scene.py for this.
   Still not available (describe them in REPORT.md as a known limit): tying knots; rotary knobs and dials with detents; sliders.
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

## Fidelity: match the video while you build (rule of 2026-11-07)

Physics and fidelity are one job, done together from the first object, not one after the other. The hour is for
both: a scene that passes the checks with simplified stand-ins is not finished.
- **Build each thing faithfully from the start.** Every object visible in the video is in the scene, with the right
  count, size, shape, arrangement and colour/texture: crumpled, bunched, folded, rolled or heaped where the video
  shows it (a crumpled tissue is a wadded, irregular lump; a bunched towel is bunched; a heap of tags is a heap of
  about that many tags) -- never a flat sheet, a single block or a few scattered pieces standing in for it. Hard
  things stay rigid; soft things are the soft kind they really are.
- **Never pass physics on a simplified stand-in and plan to add the detail later.** Shape, count and packing change
  how things settle: detail added later breaks the checks the stand-in passed. As you add or change each object, run
  `./ctl check --steps 100 --object <it and its neighbours>` (penetration, rest and finite_after must PASS) and a
  render-and-compare (`./ctl compare ...`), then go on to the next one.
- **At least 4 render-and-compare rounds** over the session (each `./ctl compare` leaves run/cmp_NNN_beside.png).
  Look at every picture object by object: what is missing, the wrong count, size or shape, misplaced, the wrong
  colour. Fix the biggest difference, re-check the physics of what you changed, compare again.
- **FIDELITY.md** in this folder: write it with your first task.json and update it after every compare round. One
  table row for every object seen in the video:

  | object | scene.py names | present | count (video / scene) | shape matched | colour matched | notes |
  |---|---|---|---|---|---|---|
  | crumpled tissue | tissue_0 | Y | 1 / 1 | Y | Y | wadded lump, about 6 cm across |
  | heap of hang tags | tag_00 ... tag_39 | Y | ~40 / 40 | N | Y | heap too flat: 2 layers, video shows ~5 |

  `present`, `shape matched` and `colour matched` are Y or N (an N says why in notes). `scene.py names` lists the
  scene's entities that make up the object (all of them, or a first ... last range); when the brief gives an object
  list, use its object names in the `object` column. Under the table, a `## Known differences` heading with a short
  list of what still differs from the video and why.
- **Tiled renderer (machines C and E):** every soft body -- cloth, paper, bags, soft bodies, particle ropes -- renders
  plain white there whatever its material, so white in the render is not a missing colour. Check a soft body's colour
  and texture in scene.py (the material you set) and its shape by geometry (its vertex extents, its silhouette in the
  comparison). Never swap it for a rigid stand-in to get colour.
- **When to stop.** Stop early only when the checks pass, you have done at least 4 compare rounds, and FIDELITY.md
  shows every object present with shape and colour matched. Otherwise keep improving fidelity, re-checking physics
  for each change, until about 10 minutes before the deadline, then finalise REPORT.md, task.json and FIDELITY.md.
  The runner checks this: a session that stops early with fewer than 4 compare rounds, without FIDELITY.md, or with
  unmatched rows is sent back to carry on.
- When a faithful object will not pass the physics checks, fix the physics (spacing, contact settings, mesh, support),
  not the object; if it still fails, say so in REPORT.md and leave the decision to the gates and the repair session.

## The Isaac check, during the build

Your scene is delivered only if it also passes an independent Isaac Sim (PhysX) rest check on the exported USD.
Run that check yourself while there is still time to fix what it finds:

    ~/rss/runner/isaac_try_c.sh start    # export this folder + Isaac rest check, on the Isaac machine (1-3 min)
    ~/rss/runner/isaac_try_c.sh result   # PASS/FAIL and which bodies, soft objects or joins moved, and by how much

Run `start` once the scene builds and `./ctl check` passes (keep working while it runs), and again after your last
physics change, at least ~10 minutes before the deadline. Fix what `result` reports with the smallest change:
- a rigid body that drifts a few mm to cm usually starts slightly inside or above another one: move it by that amount;
- soft pieces that fly off or fall through usually start overlapping: in Isaac, stacked soft layers (sheets, tags,
  cloth, bag contents) need about 1 mm between them;
- a join that slips needs break_force at least 3x the weight it holds, and its parts must start at the mated pose.
If it says the service is not running, skip this check. Say in REPORT.md whether the Isaac check passed.

## The scene linter, during the build

The failures the delivery gates and the reviewers keep finding by hand are encoded in a linter. Run it from this
folder while the page is up (it reads the built scene from the page, takes a few seconds and changes nothing):

    ~/rss/runner/lint_scene.sh           # prints each finding: what is wrong, which objects, the measured number, the fix

Run it after placing each group of things (together with that group's `./ctl check`), after any change to soft
things (their spacing, meshes, materials or the physics backends), and once more before you finish, after the last
physics change and before the last `isaac_try_c.sh start`. It checks, among other things:
- soft pieces (cloth, paper, tags, bags, foam) closer than about 1 mm to each other, or stacked on a solver whose
  soft contact distance is under 1 mm: Isaac keeps 1 mm between soft pieces and blasts closer ones apart. The fix is
  a contact radius of about 1.1 mm (VBD particle_self_contact_radius .0011, margin about 1.5 times that) with the
  layers pitched to match, not only a bigger authored gap: the settle re-packs layers to the contact distance;
- soft meshes with sliver or zero-area triangles or edges under 1 mm (use a coarse, evenly shaped mesh);
- round parts (capsules, cylinders, spheres) lying on cloth, parts standing on an edge with nothing to lean on,
  parts floating above their support, parts overlapping at the start;
- screws whose seat has no collision geometry of their host, soft kinds routed to MuJoCo next to joins, mechanisms
  without their task.json mechanism_state check or commented out, a task that operates a screw, snap, plug or seal
  the scene does not model, and liquids (not exportable).
- (added 2026-11-09) scene.py that does not load fresh the way the exporter loads it: after an error the page can
  keep serving its last good build, so trust the scene_load finding over the page; REPORT.md or FIDELITY.md giving
  a material value (tri_ke, density, ...) that scene.py does not use (say what the code does, and why a value
  changed); tall, narrow rigid things standing only on a soft piece (a stack on a liner drifts in Isaac: give it
  rigid support under the liner or lay it on a broad face).
Fix every ERROR and WARN with the smallest change. If a finding is wrong for this scene (the clip really shows it
that way), keep the scene as it is and explain why in a "## Lint" section of REPORT.md, naming the rule; list there
any finding you did not fix. Never clear a finding by making a free thing static, fixed or kinematic, by removing it,
or by changing what it is made of. The linter is advisory: `./ctl check` and the Isaac check still decide, and a
clean lint does not replace them.

## Removing things and softening materials (rule of 2026-11-06)

Fix a failing check by moving, re-seating, re-spacing, re-stacking or giving a thing the right contact shape first.
- Background clutter may be left out or removed when that does not work: only things not named in task.json or in
  any mechanism and never touched in the clip, at most 10% of the things in the scene. Name each one and why in
  REPORT.md.
- Do not soften a material to pass a check while building: give each material its real stiffness. (A later repair
  session may soften by at most 3x, recorded; that is its decision, not the build's.)

## What you deliver (in this folder)

- `scene.py` that builds, with the clip's things at their size and place and a camera where the clip's was.
- `FIDELITY.md`: the object table and the known differences (see *Fidelity* above).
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

When the scene is done -- the checks pass, at least 4 compare rounds are done and FIDELITY.md shows every
object matched -- and REPORT.md, task.json and FIDELITY.md are written, stop: finishing early is fine then.

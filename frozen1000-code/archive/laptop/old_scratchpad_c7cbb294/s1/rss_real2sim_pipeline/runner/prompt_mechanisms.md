## Joins: snapped, glued, pressed-in parts (insert as step 4b of runner/prompt.md)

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
   `rss.snap` with `state="separate"` and `mated=(x, y, z, qx, qy, qz, qw)`: where `b` sits when
   joined, as `b`'s pose in `a`'s body frame (from the clip's end state and the parts' sizes). Without `mated`
   the joint forms where the parts stand as built, apart. Never build the sim in scene.py to patch it instead.
   Never fake a join by making a part static, fixed or kinematic, by welding it to the world, or by giving it huge
   friction or mass. Name every join in REPORT.md and use its name in task.json: a check with
   `"measure": "mechanism_state"`, `"args": {"a": "<join name>"}`, `"op": "=="`, `"value": "snapped"|"separate"|
   "joined"|"broken"` says whether it is together at the end. Read a join's state with
   `./ctl eval 'sim.mechanisms["<join name>"].state'` (set `holds_at_start` from it).
   Not available yet (describe them in REPORT.md as a known limit instead): screws/threads, zip-lock or adhesive bag
   seals, tying knots, device states (buttons, switches).

## Retrofit repair prompt (for delivered scenes whose task operates a snap/press-fit/clip/glue join)

RETROFIT SESSION. This twin was built and delivered before joins existed in RoboSimStudio. Its task operates a join
that the scene fakes: {mechanisms_hint}. Task: "{instruction}".
Add the joins the task needs with `rss.snap` / `rss.join` (rules below), and change nothing else: keep every thing's
place, size, material and look, the camera and the task. If on reading scene.py and the clip you find the task does
not operate any join after all, change nothing and say so in REPORT.md.
Steps: `./ctl status --wait`; read REPORT.md, scene.py, task.json; add the joins (and `physics=rss.MUJOCO_500HZ` if
missing); make any part a join holds a free body again if it was made static/fixed to fake the join; run
`./ctl check --camera <name> --steps 100 --object <the joined parts>` until penetration, rest and finite_after PASS;
add `mechanism_state` checks to task.json; add a "## Retrofit" section to REPORT.md (which joins, why, break forces).
Rules: no removing or renaming things, no material changes, no making free things static, stay in this folder.
Time: until {deadline} (about {minutes} minutes).

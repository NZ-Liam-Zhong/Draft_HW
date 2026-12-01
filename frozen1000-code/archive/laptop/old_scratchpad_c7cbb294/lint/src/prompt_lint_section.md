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
Fix every ERROR and WARN with the smallest change. If a finding is wrong for this scene (the clip really shows it
that way), keep the scene as it is and explain why in a "## Lint" section of REPORT.md, naming the rule; list there
any finding you did not fix. Never clear a finding by making a free thing static, fixed or kinematic, by removing it,
or by changing what it is made of. The linter is advisory: `./ctl check` and the Isaac check still decide, and a
clean lint does not replace them.

# Mechanism additions (for the agent prompt / REFERENCE)

## 1. Buttons and switches on a moving device  (patch 01)

`rss.button(...)` and `rss.switch(...)` take `on=` a part that MOVES: a free body (a hand-held drill, a phone
turned over, a speaker held up, a breaker carried in a batch) or a link of an articulated asset
(`on="cabinet/door"`, `on="printer/panel"`). Same call as before. The cap's slide (or the lever's hinge) hangs off
the device's body and travels with it. State and checks work the same way.

    scene.add(rss.box(name="drill", half=(0.08, 0.03, 0.04), at=(0, 0, 0.04), mass=0.9))
    scene.add(rss.box(name="trigger", half=(0.003, 0.008, 0.01), at=(0.083, 0, 0.04), mass=0.004))
    scene.add(rss.button("drill_trigger", "trigger", on="drill", travel=0.004, press_force=6.0, axis=(-1, 0, 0)))
    scene.add(rss.box(name="dir_lever", half=(0.003, 0.003, 0.008), at=(-0.04, 0, 0.088), mass=0.003))
    scene.add(rss.switch("drill_reverse", "dir_lever", on="drill", throw=0.5, flip_torque=0.03, pivot=(0, 0, -0.008)))

task.json: `{"measure": "mechanism_state", "args": {"a": "drill_reverse"}, "op": "==", "value": "on"}`

Rules:
- The cap or lever is its own free part (`rss.box` / `rss.cylinder` / `rss.body`), built where it rests on the
  device. It is not a link inside an asset. An asset's own key link stays as the asset built it.
- The device must be on MuJoCo (`physics=rss.MUJOCO_500HZ`, or a mix that puts rigid parts on MuJoCo).
- The cap builds right after its device. The library reorders this for you. A device that is itself
  another button's part is refused.
- Isaac export: a maximal Prismatic/Revolute joint from the device (body0) to the part, with the spring as the
  drive. It passed the Isaac rest gate and a PhysX dynamic check (the cap rides the thrown device and presses in).

## 2. Re-sticking adhesive: `rss.stick(..., restick=True)`  (patch 02)

The adhesive stays live. A sheet node (an `rss.sheet` on SuperDex; `physics=rss.SEAL_500HZ`) bonds where it is
pressed on: within `pos_tol` (default 1 mm) of the body's surface, past a contact radius. It bonds only after it
has been `release_pos_tol` (default 2 x `reach` = 8 mm) off the surface since it last let go.

- A label that starts on its backing strip, in a roll or on the table, apart from what it goes on:
  `state="peeled"`. It sticks when carried over and pressed on.
- A sticker peeled and pressed back sticks again. A carton pressed onto an adhesive dot lifts it.
- `stuck` while any bond holds, `peeled` once none does.
- A press into the surface does not count as a pull: it squeezes the bond, it does not peel it.

    scene.add(rss.sheet(name="label", size=(0.04, 0.02), cells=(8, 4), at=(-0.15, 0, 0.0025)))  # on the table
    scene.add(rss.stick("label_glue", "label", "phone", break_force=0.05, state="peeled", restick=True))

task.json: `{"measure": "mechanism_state", "args": {"a": "label_glue"}, "op": "==", "value": "stuck",
"holds_at_start": false}`

Rules:
- Built `stuck`: lay the sheet where it RESTS on the body (a contact radius over the surface, ~1 mm for the
  default 2 mm radius) and let it settle. A sheet built hovering and falling onto the surface broke its
  0.05 N bonds on the first step.
- Only a deformable's nodes on a rigid body. Sheet-to-sheet (a liner on tape, a flap on its bag) is still not
  modelled. The sheet must be on SuperDex (VBD `rss.tape` / `rss.paper` cannot).
- Isaac export: a stuck start exports one attachment, as `rss.stick` does. Re-sticking at run time in PhysX is
  the controller's job: the descriptor's `triggers.stick` gives `pos_tol_m`, `release_pos_tol_m` and `per: node`.

## 3. A snap, join or plug with a soft part  (patch 03)

Use it when the task fits, pops or unplugs something that is a deformable with no rigid body of its own: a rubber
gasket stretched onto a cap, an O-ring on a connector, a foam liner pressed into a case, a silicone membrane seated
in a frame, a cord's connector end in its port, a ribbon cable in its board connector, a strap through a clip.
Same calls as for two rigid parts: `rss.snap`, `rss.join`, `rss.plug`. One part is the soft one (a SuperDex sponge
or soft body, `rss.sheet` cloth, `rss.rod` cord or band), the other a rigid body (a static `rss.box` or `rss.body`
is fine; a slab is not a body). The library sees which side is soft.

What it does: a patch of the soft part's nodes is held at its place on the rigid part, and the rigid part feels
it. The patch is the soft part's nodes within `reach` (3 mm past a contact radius) of the rigid part's surface where
the two are joined, or the nodes you name with `nodes=` (the soft part's own indices; negative counts from its
last node, so a cord's plug end is `nodes=(-2, -1)`). Built joined, each held node is held where it rests after the
settle, so nothing moves. `break_force` is the patch's total pull off the rigid part (a push into the surface does
not count); past it the part comes free. A snap or plug brought back, with the patch's centre within `pos_tol` and
its turn within `rot_tol` of its place, snaps again and is drawn home over 0.2 s. A join never re-forms. States
and checks are the rigid ones: `snapped` / `separate`, `plugged` / `unplugged`, `joined` / `broken`.

    # a cord plugged into the phone base by its connector end, built plugged; the task unplugs it
    scene.add(rss.plug("handset_cord_plug", "handset_cord", "phone_base", break_force=8.0, nodes=(-2, -1)))
    # an O-ring lying on the tray, fitted by the task over the connector's spigot (its pose in the connector's frame)
    scene.add(rss.snap("o_ring_1_seat", "connector", "o_ring_1", break_force=5.0, rot_tol=0.3, state="separate",
                       mated=(0, 0, 0.016, 0, 0, 0, 1)))
    # a gasket already on its cap, popped off by the task
    scene.add(rss.snap("cap_gasket", "cap", "gasket", break_force=5.0, rot_tol=0.2))

task.json: `{"measure": "mechanism_state", "args": {"a": "handset_cord_plug"}, "op": "==", "value": "unplugged", "hold_s": 1.0, "holds_at_start": false}`

Rules:
- The soft part must be on SuperDex: the build's first line names what is "on superdex". Sponges and soft bodies
  are there under `rss.GENERIC`, `rss.BAG_60HZ` and `rss.SEAL_500HZ`; sheets and cloth under `rss.SEAL_500HZ`;
  a rod or band with `.with_backend("rod", rss.backend("superdex", substeps=2))`. A soft part on VBD (its kind
  routed to `vbd`) must be routed to SuperDex first, and the scene re-checked at rest; if the build says it is not
  on SuperDex, it stops. Paper and tape (`rss.paper`, `rss.tape`) cannot be on SuperDex, so a clip on a paper card
  is still not modelled. On a SuperDex backend with `feedback="off"` the join still holds and breaks, but the rigid
  part does not feel the soft one (the build warns once).
- The rigid part does not have to be on MuJoCo: no weld row is made. Do not switch the scene to `rss.MUJOCO_500HZ`
  for a soft join alone.
- Built apart (`state="separate"` with the soft part somewhere else): give `mated`, the soft part's pose in the
  rigid part's frame when fitted. A soft part's pose is the centroid of its nodes as built (of the `nodes=` ones when
  given), with the world's axes: for a ring or gasket, its centre where it sits on the boss, `(0, 0, 0, 1)` if it is
  built lying flat and the part stands upright. Held nodes that land inside the rigid part are moved out onto its
  surface (a gasket stretched over a boss).
- Built joined: lay the soft part where it rests on or in the rigid part (within 3 mm of its surface), or name the
  held nodes. A build that finds no node near the surface stops with an error that says so.
- `break_force`: at least 5 x the soft part's weight and 2 N, as for rigid parts. A part stretched over a boss pushes
  on its place at rest (a stretched O-ring on a plain spigot read 2.6 N); give it a few newtons more than that: 5 N
  for an O-ring or gasket, 5-10 N for a cord or cable connector, 1-3 N for a ribbon cable. The report's `force_n`
  shows what it carries.
- `hold` (optional) is the patch's stiffness in N/m; by default `break_force` over 1 mm, so it gives about 1 mm
  before it pops. `reach` (optional) widens or narrows the patch.
- Not modelled: two soft parts joined to each other (a soft rim snapped onto a soft case, a strap through a PVC
  badge holder), and paper or tape. Leave those out and say so in REPORT.
- `sim.mechanisms[name].set_state("snapped")` draws the patch home from where it is in a straight line over 0.2 s;
  from far away it can snag on the part on the way. A hand that carries it close first is the reliable way.
- Isaac export: a sponge, soft body, sheet or cloth patch is one `OmniPhysicsVtxXformAttachment` on the rigid body
  (enabled when it starts joined); it has no strength, so the break and the re-snap are the controller's
  (`params.soft` names the attachment, `triggers.<type>` has `per: patch`). A rod's patch is a `FixedJoint` from the
  rigid body to the rod's capsule that holds it, with `breakForce`, exported when it starts joined.

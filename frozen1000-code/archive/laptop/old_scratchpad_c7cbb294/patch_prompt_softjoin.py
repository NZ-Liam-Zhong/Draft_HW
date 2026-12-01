"""Prompt text for soft-part snaps/joins/plugs (patch 03, user-approved 2026-11-06). No braces (prompt.md is formatted)."""
import sys, shutil
anchor = "   laid where it RESTS on the body, never hovering above it.\n"
add = (
"   **A snap, join or plug with a SOFT part** (a rubber gasket on a cap, an O-ring on a connector, a foam liner in a\n"
"   case, a membrane seated in a frame, a cord's or ribbon cable's connector end in its port): use the same calls,\n"
"   `rss.snap` / `rss.join` / `rss.plug`, with the soft part (a SuperDex sponge or soft body, `rss.sheet` cloth, or an\n"
"   `rss.rod` cord or band) and a rigid body; the library sees which side is soft. A patch of the soft part's nodes is\n"
"   held at its place on the rigid part (its nodes within ~3 mm of the rigid surface, or the ones named with `nodes=`;\n"
"   negative counts from the end, so a cord's plug end is `nodes=(-2, -1)`); `break_force` is the patch's total pull\n"
"   off; a snap or plug brought back re-forms, a join does not. States and the mechanism_state checks are the usual\n"
"   ones (snapped/separate, plugged/unplugged, joined/broken). Built apart: give `mated`, the soft part's pose in the\n"
"   rigid part's frame when fitted (a soft part's pose is the centroid of its nodes, with world axes). Built joined:\n"
"   lay it where it rests on the rigid part. break_force: 5 N for an O-ring or gasket (a stretched one already pushes\n"
"   ~2-3 N at rest), 5-10 N for a cord connector, 1-3 N for a ribbon cable. The soft part must be on SuperDex\n"
"   (sponges and soft bodies under rss.GENERIC / rss.BAG_60HZ / rss.SEAL_500HZ, sheets and cloth under\n"
"   rss.SEAL_500HZ, a rod with .with_backend(\"rod\", rss.backend(\"superdex\", substeps=2))); one routed to VBD must be\n"
"   moved to SuperDex and the scene re-checked at rest. Do not switch the scene to MuJoCo for this. Not modelled: two\n"
"   soft parts joined to each other, and clips on paper or tape -- leave those out and say so in REPORT.md.\n")
for p in sys.argv[1:]:
    t = open(p).read(); shutil.copy(p, p + ".bak_softjoin1106")
    assert t.count(anchor) == 1, p
    assert "{" not in add and "}" not in add
    open(p, "w").write(t.replace(anchor, anchor + add))
    print(p, "updated")

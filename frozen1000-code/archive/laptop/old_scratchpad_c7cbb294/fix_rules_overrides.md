# Fixes approved beyond the fix rules

The fix rules (fix_rules.py, 2026-11-06) hold an automatic fix for review when it removes more than 10% of the
rigid bodies or the soft pieces. These held fixes were approved by the user anyway. Each entry says what the edit was, so
the cases where a larger edit is needed can be told apart.

## 2026-11-09 egoinfinity__Video_3292c0be13c6 (E clean-up lane, isaac)
- Count change: rigid bodies 68 -> 46, soft pieces 3 -> 2.
- What was removed:
  - The soft piece `backdrop_net`, a background lattice net that is never touched or named in the task.
  - Most of the body drop is NOT a removal. `cabinet_cable` was re-laid as a 10-segment straight lead instead of
    32 segments. Under MuJoCo a rod is a chain of bodies, so each segment counts.
- Why: the net is an open lattice (3 mm knot squares on thin strands). It fell at nearly free-fall speed in VBD whatever
  was held, stiffened or iterated, so it never came to rest. The curtain was kept: its side edges are now held as well,
  and its rest mesh is now its settled shape. The cable was being thrown about 0.75 m because `rss.rod` ignores
  `nodes=` under MuJoCo.
- Lesson for the rules:
  - The soft-piece share is coarse when a scene has 2-3 soft pieces: removing one is 33-50%.
  - Rod segment count is not an object count. Count rods by name, not by body.

## 2026-11-09 egoinfinity__GX011177_29da64b482ee (E clean-up lane, stalefail)
- Count change: rigid bodies 19 -> 19, soft pieces 2 -> 1.
- What was removed: the soft piece `curtain`, a 1.30 x 1.72 m pleated room curtain at the edge of the frame. It was
  pinned at the top only and is not in the task. Its rigid rail stays.
- Why: it is numerically unstable in VBD. It flapped 100-250 mm at rest in both RSS and Isaac and sped up from
  rest. Re-folding, damping, re-seating, 3x softening, a SuperDex switch and shortening all failed. A 0.85 m cut
  still crept 74 mm.
- Lesson for the rules: same as above. With 2 soft pieces, any removal is 50%. A long, top-pinned background curtain
  is a known VBD instability, and removing it is acceptable.

## Pattern so far (2 of 2)
- Both overrides removed ONE background cloth: unnamed in the task, untouched in the clip, and outside any mechanism.
  Both scenes had only 2-3 soft pieces.
- Candidate rule change (not deployed): allow removing one background soft piece that is not in the task, not
  touched, and not in a mechanism, even when that exceeds 10% of the soft pieces, provided the fix notes say why. Count
  rods by entity, not by segment body.

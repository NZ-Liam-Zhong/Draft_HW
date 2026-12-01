# Check-tier rubric (frozen-1000, draft 2026-11-20)

Every check in `success.checks` and `level2_checks*` gets exactly one tier.

| Tier | Question it answers | Where it is judged | Effect |
|---|---|---|---|
| **CORE** | Would a person look at the end state and say the task is done? | Level 1 gate (all CORE must hold together for the hold window) | Strict pass/fail. Any CORE failure = scene not done. |
| **DETAIL** | Was it done the way the video did it (exact position, tightness, neatness)? | Level 1, scored | Reported as a fraction (DETAIL passed / DETAIL total). Never gates. |
| **PROCESS** | What happened along the way (counts, order, pressed/turned/held, held-in-hand)? | Level 2 (trajectory/video) | Already user-approved route. Never gates Level 1. |

## Hard rules
1. **Every scene has at least one CORE check per outcome named in the instruction.** Containers filled, closures closed, items placed, parts assembled or seated. A CORE check can get a meaning-based tolerance. It is never dropped, demoted to DETAIL or moved to Level 2.
2. **If the twin can't reach a CORE state, the twin is broken. The tier stays.** The scene is NOT_VALID until the twin or goal is fixed. Moving a check to Level 2 "because it won't close in Isaac" is not allowed under this rubric (see open question 1).
3. **A CORE check that can't be measured, or that measures the wrong thing, is a defect** (FLAG-U or FLAG-W). The scene is NOT_VALID until the check is respelled to keep its meaning.
4. **Only one CORE check per meaning.** A second check of the same outcome (for example a region *and* a distance for "beside") becomes DETAIL. Keep the check that matches the meaning best.
5. **End-state counts are CORE. Episode counts are PROCESS.** "4 cartons in each mailer" is CORE. "Pumped 3 times" is PROCESS.
6. **Interchangeable items are checked without names.** "Any 4 distinct cartons inside" is the check, not "carton_04, carton_08 … inside".
7. **"At rest", "released" and "not held" are one generic Level 1 settle rule.** They are not task checks. A task check that only restates them (for example `speed <= 0.01`) becomes DETAIL.
8. **Preservation clauses** ("the case stays closed", "the other stock remains") are DETAIL, unless the instruction itself is about not disturbing something.

## Borderline cases
- **Folds (paper, film, cloth).** A fold that is the *closure* ("fold the flap closed", "tuck the end") is CORE. "Closed" means the flap lies across the opening: its tip has crossed the fold line and is within about half its open-state distance of the target. Exact crease position, tuck depth and fold count are DETAIL. Folding an item *before* bagging it (strap loops, film wrapped around a product) is DETAIL. Its outcome is "it fits inside", which containment already checks.
- **Seals and zips.** "Sealed" or "pressed closed" is CORE. Meaning: the mouth lips are together, with a gap of max(5 mm, 10% of the mouth width) or less over at least 80% of the mouth length, held for 1 s. Adhesion and airtightness are not simulated, so they are never required. A `mechanism_state == closed` counts only if it can't be true while the mouth is visibly open. Otherwise pair it with the geometric check (FLAG-W).
- **Flaps on bags or mailers.** These are closures, so the fold rule above applies. A lip within a few mm of a landing band is DETAIL. The flap being folded over is CORE.
- **Bags and other soft containers in a region.** The centroid must be inside the region and at least 0.8 of the vertices inside, because film mouths and edges hang over rims. Rigid contents in a soft container: at least 0.95, with the mouth capped. Soft contents (cloth, tassels): at least 0.9.
- **Stacks and "on X".** CORE = supported by X: the bottom is above X's top, and the footprint overlaps X by at least 50%. Exact alignment or squareness with the stack is DETAIL.
- **Orientation.** "Upright" or "returned" is CORE only when the instruction implies it, with a tilt of 25° or less. Tighter limits (for example `upright >= 0.97` ≈ 14°), "parallel" and "aligned long sides" are DETAIL. Exception: the orientation *is* the task ("stand it up", "turn it over").
- **"Neat", "even", "aligned", "in a row".** Order and membership are CORE when the instruction names them: "black at far left", "new bundle at the left end" mean the right order, and each item in the row band at ≥ 0.9. Exact slot fill (≥ 0.99), spacing, straightness and evenness are DETAIL.
- **Assembly or seating.** "Inserted", "seated" and "screwed in" are CORE as an end state: the part is inside the receiving cavity, or the seated state is set. *That it was turned or pressed* is PROCESS.
- **Clip ends mid-action.** CORE follows the instruction's outcome, not the last video frame (open question 2).

## Meaning-based tolerances
- Set tolerances from the object and the meaning (cavity bounds, flap length, mouth width), not from the video's exact final pose.
- "Inside" = inside the cavity: from the floor up to the rim, and within the walls. It is never a thin band at one height.
- "Beside" or "near" = within about one object width. If a region already encodes it, use the region and make the distance DETAIL.
- "Cleared from the area" = outside the named work region, not "x m from object Y".
- Rigid revolute closures (box flaps, lids): keep tight limits (within about 5–10° of fully folded). Softness is not an excuse for a rigid joint.

## Flags
- **FLAG-U** unmeasurable: the grader can't evaluate it (wrong args, a missing prim, an MPM field).
- **FLAG-W** wrong thing: it can pass while the outcome is absent, or fail while the outcome is present.
- **FLAG-T** twin defect: the twin or goal can't reach a CORE state. Fix the twin, keep the tier.
- **FLAG-S** scope: the scene asks for more or less than the instruction.

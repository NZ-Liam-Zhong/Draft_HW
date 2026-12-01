# egoinfinity__GX011112_7a6367ded0f4

## What still differs from the reference

First complete scene draft. The carton is a free jointed body with eight hinged flaps. Hardware bags use the shipped SuperDex `rss.bag` shell with a locally shaped upper layer around rigid aggregate contents. Tape uses flexible `rss.sheet` membranes and `rss.stick` laminate bonds on dynamic backings. Supply cartons, floor and rack are geometric models. Camera, rest and adhesion validation are in progress. No routine or take is required in this batch.

## Shortcuts and departures from the reference

Tape dispensing, cutting and continuous pressure-sensitive adhesion are approximated by two pre-cut strips. Each 1.2 mm thick dynamic backing is fastened across the carton seam by two initially separate breakable `rss.snap` mechanisms: `bottom_adhesion_near`, `bottom_adhesion_far`, `top_adhesion_near`, `top_adhesion_far` (12 N, 0.45 Nm). These joints approximate adhesive contact and are not a literal snap-fit in the video. `bottom_tape_laminate` and `top_tape_laminate` are `rss.stick` bonds from the flexible sheets onto those backings (0.08 N per node). No moving part is glued to the world. The robot replaces the seated human and is mounted behind the carton; no human geometry is built. Bag contents are rigid aggregates instead of many individual fasteners. No bag seal is claimed. Stock packaging stays static because it is not moved in the clip.

## Readings judged

Read `ref/contact.jpg` for the complete 65 s clip, plus first-frame and packing/opening stills. Timeline: bottom taping 3–27 s, turn/open 27–34 s, two transfers 34–42 s, top folding 42–51 s, top taping 51–61 s. Live build and gates pending. Task goals are designed to be false initially: two containment checks and four adhesive mechanism states.

## Assumptions

No dimensions supplied. Carton assumed 440 × 240 × 284 mm with 4 mm cardboard panels. Bags approximately 170 × 140 mm, each holding a 100 g aggregate. Flap crease friction 0.035 Nm and damping 0.02; no motors. Tape width 48 mm and pre-cut length 420 mm. Tape bond strength and paper/plastic properties are engineering assumptions, not measured. All surface textures are procedurally generated; no reference-frame projection or cropped object/background texture is used. Camera and lighting remain under refinement.

## Gate result (runner)

Attempts: build, repair, fresh; kept attempt 2 (fresh).

- 0 build: local -- 0 of 23 bodies and 2 of 6 deformables failed
- 1 repair: local -- 0 of 23 bodies and 1 of 6 deformables failed
- 2 fresh: pass -- passed (strict)

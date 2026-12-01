# IN-SIM PACKING tool: status at the P1 stop point (2026-11-29, about 23:55Z)

**P1 did not pass inside its 1.5 h cap, so P2 and P3 were not started.** Nothing was posted to the job pool, nothing was
uploaded to the bucket, and no goal under `rewrite_v3/goals/` was touched.

- The packing driver runs end to end on a VM: plan, in-sim packing, goal file, goal_settle, Level 1 control (4-6 min per run on the small scene).
- On the scene I picked first (e5d9d, three 11-18 mm parts into a 70 x 105 mm ziplock) it packs the parts between the films, but the result does not survive: 12 runs, one (p1i) had every CORE check true at the end of packing, none had CORE true on the re-rested goal, none passed the L1 control.
- One last run on a large-part scene (c06c78, wallet into mailer, 8 bags) was still running at hand-back: 3 of 8 mailers packed, carried and released with the wallet between the films each time. Its settle and L1 control have not run. It is the only Isaac process I left on rss-fix-l4e (`bash dev/pack_job.sh p1m`, PID 618258); it ends by itself and writes `~/packdbg/runs/p1m/work/run/out/verdict.txt`.

## Why the film presses into, or lets through, the small parts

Measured on the released scenes (script `pack/dev/film_res.py`, run on the VM):

| | e5d9d ziplock_bag | c06c78 mailer_01 |
|---|---|---|
| film sim mesh | 156 nodes, edge 10.0 mm (max 15.1) | 410 nodes, edge 17.5 mm (max 24.8) |
| film contact / rest offset | 2.0 mm / 0.5 mm | 1.2 mm / 0.1 mm |
| film thickness, Young's modulus | 1.0 mm, 26.7 MPa | 0.8 mm, 33.3 MPa |
| packed parts (sorted extents) | bracket 12 x 18 x 48, bolts 11 x 14-16 x 62 mm | wallets 21-34 x 128-142 x 204-208 mm |
| part footprint width / node spacing | 1.1-1.8 | 7-8 |
| part collider | convexHull | (rigid body) |
| scene | TGS, GPU dynamics, CCD off, 500 Hz | same, 960 Hz |

1. **It is a resolution effect, not a wrong material value.** The e5d9d parts are 1.1-1.8 film node spacings wide. A film
   only collides at its nodes, so a part that narrow has 0-2 nodes under it and the film triangles cut through it. The
   grader then reads either "film point inside the item" (a node more than its 1 mm `FILM_PEN_M` inside the collider) or
   "film does not support the item" (the node under the footprint sits 3-4 mm above the part's lowest point). Both were
   seen: p1f/p1j/p1l `film_points_inside_item 1`; p1l fastener_02 `item_bottom 0.7400, film_under_min 0.7429`.
   The film is also stiff in-plane (E x t = 27 kN/m, so 1 % strain on a 70 mm bag is about 18 N against 18-22 g parts): any
   leftover strain pushes nodes into a part or throws the bag (p1h: bag shot 90 mm and flipped on pin release).
2. **Unsupported film leaks.** Held in the air on its pins, the film let the bracket and one bolt fall through within
   about 15 s (p1e: film only above the parts, depth 110 mm in a 105 mm bag). With a support plate under the bag the same
   parts stayed between the films through every stage (p1f, p1h-p1l).
3. **Large parts: so far yes, they hold.** c06c78 run p1m: wallets 01-03 read film above and below after insert, close, carry
   (0.77-0.97 m), set-down and pin release; film strain while open p99 1.03-1.04 (e5d9d: 1.34). The l2op bag test had
   3/3 containment for wallet_04 in mailer_04 on this scene. Not yet shown: CORE on the settled goal and the L1 control.
4. **Material or exporter?** The node spacing comes from the exporter's film meshing (10 mm on a 70 mm bag); the offsets and
   stiffness are material/collision values the exporter writes. The failure follows the spacing-to-part ratio, so it is an
   exporter resolution choice meeting small parts, not a material value that is off.

### Smallest fix without re-exporting film (not tried: these are proposals)

- **A. Size threshold (no code or physics change).** Pack only scenes whose smallest rigid packed part has a footprint
  width of at least 2 film node spacings. Evidence for the 2x line is two points only (1.1-1.8 fails, 5.4+ holds so far);
  the band between 2 and 5 is untested.
- **B. Load-time rest offset on the packed parts** (session layer in the pack/L1 run, e.g. part `restOffset` +1 mm so film
  nodes are held 1 mm off the part): this would stop the ">1 mm inside" reading but changes contact physics for the
  graded run, so it needs your decision; it does not make a 12 mm part catch more film nodes.
- **C. Keep the goal's bag on its support and judge the packed state directly** (already in the tool: if goal_settle's
  re-rest fails, the packed state itself goes to the L1 control). Helps only the re-application step.

### The 33 scenes against the 2x line

Node spacing is estimated as sqrt(2 x mouth x depth / nodes) (matches the measured 10.0 and 17.5 mm within 6 %); footprint =
the middle extent of the smallest rigid packed part. Full table: `tools2/PACK.tsv`.

| class | scenes |
|---|---|
| ABOVE (>= 2x), rigid parts | 2dc16d71 (5.3), 45867f5c (6.0), 5c4a7756 (2.5), 8c34603b (5.1), GX011422 (16.8), c03acad4 (8.3), c06c7816 (5.4), d6784057 (5.4), f36866f8 (8.5), fc14daef (32.4) |
| BELOW (< 2x) | raw_e5d9d (1.4), d69e0064 (0.6, 6 mm refills), eval_2__c1bce (1.2), 019fe1f5 (0.9, nail file; its 3 packets are film) |
| no rigid part size (items are film cards / volume bodies / link chains, or size not read) | 0ead91b2 (18 clasps, size not read: likely near the line), 26552dad, 39fc7ea2, 3cf90ff9, 6489ab82, GX011128, b0d62d1d, b9f27076, 019fdbd0, 019ff0a1, 019ff122, 019ff5d7 |
| no film packing in the task (tool does not apply) | 08dbb2f2 and 11ce18cd (rice), 3da8c7b7 (bottles in cartons), 57a673dd (tags in boxes), 84d6a129 (shell in a volume case), 019feb95 (hairpins on a card), GX011136 (plan found no film bag with a mouth once names were mapped: not checked further) |

Caveats on the ABOVE list: 2dc16d71 is nested (zip bags into a collection bag), fc14daef is one shell with 11 pockets
(the plan sees one mouth), and the ring-case scenes are flagged "mouth tight" (case mid width + 2 x height exceeds the mouth).
The upright-bag scenes (26552dad, 39fc7ea2, b0d62d1d, b9f27076) keep their earlier physical finding (floppy bags do not stand).

## Method (what the tool does)

1. **Plan** (`pack_spec.py`, offline): item -> bag pairs from the task's own CORE containment checks; bag mouth, lips,
   normal, inward axis and sealed end as l2op `bag_spec.py`; nesting order; where the base goal puts each bag.
2. **Start state**: base goal without the packed things (single rigid parts stay at their scene start, bags at their start
   shape, their seals open).
3. **Packing** (`pack_routine.py` under level2 overlay 6776e333 with `--pre-attach pack_pins.py`), no robot:
   kinematic pins on both lips and the sealed end (l2op bag test), plus a kinematic 2 mm support plate. The bag is lifted
   on pins and plate clear of clutter, the mouth opened, each part put in front of the mouth by a pose write and pushed
   in along the inward axis by l2op's force-capped wrench servo to its slot, the mouth closed, the bag carried to the
   base goal's place, set down by feel, the plate sunk through the support with the pins following, pins released.
4. **Goal**: base goal + poses of moved bodies + every moved film's points + the seal strips and seal state as they are.
5. **goal_settle**, then **L1 control** (`level1.py`); if the re-rest fails, the packed state itself is given to the L1
   control (same attempt, recorded as `goal_used: packed`).
6. Robust trials: `robust.py` copy with `--goal-dir` (written, never run).

Things found on the way that the tool now handles: a static box 30 mm in front of the e5d9d mouth (hence packing in the
air); the tensor rigid-body view disables `apply_force_at_pos` wrenches (pose writes go through USD instead); pins left
6 mm above the support strain the film and throw the bag on release; parts crowd the sealed end (seam margins in the slots).

## P1 runs (all on rss-fix-l4e, `~/packdbg/runs/<run>/`)

| run | change | CORE at end of packing (bracket, bolts of 2, off-surface) | on re-rested goal |
|---|---|---|---|
| p1a, p1b | first driver, on the table | 0, 0, 1 (parts blocked by the static box) | fail |
| p1c | pack in the air on pins | 1, 1 of 2, 1 | fail |
| p1d, p1e | middle-lane entry, diagnostics | 0, 1 of 2, 1 (parts fall through the unsupported film) | fail |
| p1f | support plate | 0, 0, 1 (8 mm drop at set-down; film node in bracket) | fail |
| p1g | narrow top-lip pin | 0, 1 of 2, 0.97 (one bolt shot out) -> reverted | fail |
| p1h | gentle plate hand-over | 0, 0, 1 (bag thrown at pin release) | fail |
| p1i | pins lowered with the plate | **1, 2 of 2, 1** | fail (film node in bracket, bolts 0) |
| p1j | seal strips + seal state in the goal | 0, 0, 1 (film node in bracket) | fail |
| p1k | seam margins | 1, 0 of 2, 1 | bracket holds, bolts 0 |
| p1l | per-part diagnosis, direct L1 of packed state | 0, 1 of 2, 1 | fail both ways |
| p1m | c06c78, 8 mailers | running at hand-back | - |

Identical code gives different outcomes run to run (GPU PhysX), so a single P3 attempt on a below-threshold scene would be a coin toss at best.

## Code (dev only, `scratchpad/pack/dev/`, same files in `~/packdbg/dev/` on rss-fix-l4e; not published to `jobpool/inputs/pack/`)

| file | md5 |
|---|---|
| pack.py | b60c474a1880375522135dc6e8ca24bb |
| pack_spec.py | 39cd3d3ef8f466a6e7d58c4865c73321 |
| pack_pins.py | 522b6fdaed77939a1454c302c86d8422 |
| pack_routine.py | 89f5ea133dd98fda0e22c09ac666a341 |
| pack_job.sh | c5734607574ebc20a821e0d7cb453da6 |
| pack_queue.sh (jid = 12 chars of sid + 4 hex of md5, `3_pack_<jid>.md`; never run) | f9f5d962a72f4adb83ce59d7b5c4c781 |
| robust.py (l2op c5ffb68c + `--goal-dir`) | a2efe8003d5841bc830774c3eecc393f |
| unchanged l2op copies: mouth.py 6c1da15e, mact_source.py 0c65e4a5, v3task.py 29b84501, robust_routine.py 9bfd52f4, level2 overlay 6776e333 | |

Run p1m's exact code copies (with md5s in its job.log) are in `~/packdbg/runs/p1m/work/code/` on rss-fix-l4e; its pack.py is f70e7671 (the listed b60c474a adds only a plan-sweep switch).
Not exercised at all: bag-in-bag, film-card items on a pin, articulated cases, eval packages, the pool job and queue scripts, the robust stage.

## Per-scene table

No scene has a final PASS or EXCLUDED from this tool: the P1 gate stopped the build. See `PACK.tsv` (33 rows: status, plan, size class).

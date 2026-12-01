# Per-scene rubric classification for TRIAL50. sel = indices into success.checks unless prefixed "<listname>:".
# tiers: CORE, DETAIL, PROCESS, SETTLE (folded into the generic L1 settle/released rule), DUP (duplicate of another check)
C,D,P,S,DUP='CORE','DETAIL','PROCESS','SETTLE','DUP'
S50={}
def sc(n,cat,neg,summary,rules,missing=(),pred=None):
    S50[n]=dict(cat=cat,neg=neg,summary=summary,rules=rules,missing=list(missing),pred=pred)

sc(1,'G','PASS (measured: all 4 false at start)',"Parts in bin: CORE kept but the box is a +-13x33 mm pocket at the bin origin (pose replication, FLAG-W); 'upright' named in the instruction is unchecked.",
 [('0-2',C,'respell: origin inside the bin cavity (any compartment), floor..rim','FLAG-W','tiny pocket box at bin origin, not the cavity'),
  ('3',D,'','','next_to is from the video, not the instruction')],
 [('each part upright (tilt <= 25 deg)','FLAG-S','"arrange them upright" not checked')])
sc(2,'L','PASS (measured)',"Disassembly: screws loose + clamps separate + parts on desk are CORE; frame distance is a second check of 'separated'.",
 [('0-5',C,'keep','',''),('6-8',C,'keep (snap state is pose-verified)','',''),('9',D,'','','same meaning as cross_clamp separate'),('10-19',C,'keep','','')])
sc(3,'L','PASS (native source_initial: OnTop false, hull gap 14.5 mm)',"Bottle upright on plate (native eval, checks converted at run time).",
 [],pred=[('OnTop(gum_bottle,plate)',C,'keep','',''),('Upright(gum_bottle)',C,'5 deg -> 25 deg','',''),('Upright(gum_bottle) #2',DUP,'','','duplicate predicate'),('OnTop(gum_bottle,plate) #2',DUP,'','','duplicate predicate'),('OnTop(plate,table)',D,'','','preservation')])
sc(4,'P','PASS (measured)',"Ring box: seal omitted because the loaded bag ejects the box; 'seal it inside the zip-lock bag' has no check.",
 [('0',C,'keep','',''),('1',C,'keep (hinge geometry)','',''),('2',D,'','','second check of "closed"; hinge angle is the geometric one'),('3',C,'keep','',''),('4',C,'centroid in bin + >=0.8 of film vertices','','film edges overhang')],
 [('bag mouth sealed (lip-gap rule)','FLAG-T','seal removed: loaded bag ejects rigid contents')])
sc(5,'U','PASS (measured: tissue 0; tool checks true = qualifiers)',"Sweep tissue: tissue in dustpan CORE; 'leave tools resting on the table' is a named end-state clause (CORE, holds at start as a qualifier).",
 [('0',C,'keep (soft, >=0.9 points)','',''),('1-2',C,'keep','','named secondary clause; true at start, paired with tissue check'),('3-4',S,'','','at rest = generic settle rule')])
sc(6,'L','WEAK (only CORE: 0.126 m at start vs <=0.105 m; 21 mm nudge passes)',"Bezel beside board is the only measured change; carrier snaps restate the start state.",
 [('0',C,'keep; margin to start is 21 mm','FLAG-N(weak)','start 0.1257 m'),('1',D,'','','carrier returned = start state; lift is PROCESS'),('2',D,'','','trial fit is PROCESS')],
 [('inspect / lift carrier / trial fit','PROCESS','L2 only')])
sc(7,'P','PASS (measured)',"Four rings/cases/bags: seals removed (loaded bags eject cases); 'seal each case inside its bag' unmeasured.",
 [('0,4,8,12',C,'keep','',''),('1,5,9,13',C,'keep','',''),('2,6,10,14',C,'centroid in tray + >=0.8 film vertices','',''),('3,7,11,15',C,'keep (snap is pose-verified: lid within 5 mm/5 deg)','',''),('16',C,'keep','','')],
 [('4 bag mouths sealed','FLAG-T','seals removed from twin')])
sc(8,'G','PASS (measured: tissues 0; dustpan/broom on table true = qualifiers)',"Sweep 3 tissues; broom placed 'next to the dustpan' is named but unchecked.",
 [('0-2',C,'keep','',''),('3-4',D,'','','dustpan on table: preservation'),('5-6',C,'keep','','broom back on table: named, true at start (qualifier)')],
 [('broom next to dustpan (within ~1 broom width)','','named in instruction')])
sc(9,'P','PASS (measured)',"Clasps bagged: 'roll the bag closed' has no check (notes admit); next batch identities are arbitrary names; notes still say VALIDATION FAILED (clasp moved 9.4 m).",
 [('0-11',C,'keep (the weighed batch is a defined set)','',''),('12',C,'centroid in pile + >=0.8 film vertices','',''),('13-24',C,'any 12 loose clasps in weigh_zone (count, not names)','FLAG-W','arbitrary designation of loose_clasp_13..24')],
 [('bag rolled closed (mouth closed, lip-gap or roll metric)','FLAG-U','no roll metric in vocabulary'),('(note) idle-gate instability claim','FLAG-T','stale or real: check')])
sc(10,'L','PASS (native source_initial: Inside false, gap 35.6 mm)',"Gum container upright in bowl (native eval).",
 [],pred=[('Inside(gum_container,white_bowl)',C,'keep','',''),('Upright(gum_container)',C,'5 deg -> 25 deg','',''),('Upright(white_bowl)',D,'','','preservation'),('OnTop(white_bowl,table)',D,'','','preservation')])
sc(11,'L','PASS (measured: rice-in-pan 0; others true = qualifiers/preservation)',"Rice scoop: rice in pan CORE; mug back on table CORE; spot/spill/pot/pan are DETAIL.",
 [('0',C,'keep (>=8% = one scoop)','',''),('1',D,'','FLAG-W(mild)','world-fixed box at the mug start spot, not the mug cavity'),('2',D,'','','exact spot'),('3',C,'keep','','mug back on table'),('4',C,'0.97 -> cos 25 deg (0.906)','','mug placed back implies upright'),('5',S,'','',''),('6-9',D,'','','pot/pan preservation'),('10',D,'','','spill <=3% = how')])
sc(12,'L','PASS (notes: measured start 0.020 m, joint 0)',"Feed to target: one CORE (bar at target); joint travel is the same meaning.",
 [('0',D,'','','same meaning as 1'),('1',C,'keep 3 mm','','')],[('turn wheel / stop feed','PROCESS','')])
sc(13,'P','PASS for task spools (measured 0); 43 preservation checks true at start (DETAIL)',"12 spools to fill 3 compartments, but checks require 10 named spools assigned to fixed compartments (robot_instr cap 'at most 10'); 'until all compartments are full' cannot pass.",
 [('0,2,4,6,8,10,12,14,16,18',C,'count per compartment (rows of 5), interchangeable spools','FLAG-W,FLAG-S','named spools pinned to ordinals; 10 of 12'),
  ('1,3,5,7,9,11,13,15,17,19',C,'upright 15 deg -> 25 deg','',''),('20-45',D,'','','prepacked preservation'),('46-58',D,'','','aligned rows = neat'),('59-72',D,'','','not on floor = preservation')],
 [('fifth compartment full (needs spools 11-12)','FLAG-S','instruction says 12 / all full; checks cap at 10')])
sc(14,'L','PASS (measured: on-plate 0)',"Bottle upright on plate (eval package).",
 [('0',C,'keep','',''),('1',D,'','','redundant with the region z band'),('2',C,'5 deg -> 25 deg','',''),('3-4',D,'','','plate preservation')])
sc(15,'L','PASS (measured)',"Two stacks of two: named cartons in fixed slots (notes: permutable); slot fill 0.99 is pose replication.",
 [('0-3',C,'stack rule: any 2 cartons on shelf, each with 1 carton supported on it (>=50% footprint); slot fill = DETAIL','FLAG-W','names + exact slots')])
sc(16,'L','PASS (measured; sleep end-state true at start -> PROCESS)',"Printer: toner swap, paper load, cover/drawer closed are CORE; wake-then-sleep is history only.",
 [('0',P,'','FLAG-N','asleep holds at start; history args deferred'),('1',D,'','','implied by replacement seated in the same bay'),('2',C,'keep (pose-verified snap)','',''),('3',C,'keep','',''),('4-6',C,'keep','',''),('7',C,'keep (hinge geometry)','','qualifier, true at start'),('8',C,'keep','','qualifier'),('9',D,'','','second check of cover closed')])
sc(17,'L','PASS (measured)',"Six parts upright in a row in the leftmost compartment.",
 [('0-5',C,'keep','',''),('6,8,10,12,14,16',C,'15 deg -> 25 deg','',''),('7,9,11,13,15,17',D,'','','row alignment = neat')])
sc(18,'L','PASS (native source_initial: OnTop false, gap 29.8 mm)',"Bottle upright on plate (native eval).",
 [],pred=[('OnTop(gum_bottle_1,plate_1)',C,'keep','',''),('Upright(gum_bottle_1)',C,'5 deg -> 25 deg','',''),('Upright(gum_bottle_1) #2',DUP,'','',''),('OnTop(gum_bottle_1,plate_1) #2',DUP,'','',''),('OnTop(plate_1,table_1)',D,'','','')])
sc(19,'U','PASS (measured)',"Sweep 2 tissues; tools on table CORE (qualifier); speed/hands-clear are the generic settle rule.",
 [('0-1',C,'keep','',''),('2-3',S,'','',''),('4-5',C,'keep','','named clause, qualifier'),('6-7',S,'','','released')])
sc(20,'L','PASS (measured)',"Tins 2 right / 3 left: canonical tin names (notes: permutable).",
 [('0-4',C,'count: any 2 tins in right, any 3 in left','FLAG-W','named interchangeable tins')])
sc(21,'G','PASS (measured 0.2085 vs 0.12)',"Wristbands: grouping checked, 'on the white work mat' not; fold holds at start; wipe is history.",
 [('0',C,'keep','','')],
 [('both bands on the work mat (region)','','named'),('second band folded','PROCESS','FLAG-N: folded at start, end state cannot measure it'),('both bands wiped','PROCESS','coverage history')])
sc(22,'G','PASS (measured: pending/0)',"Printer: paper in cassette CORE; 'close the cassette' unchecked; wake/sleep is history.",
 [('0',P,'','','press sequence, latch reads pending at start'),('1',C,'keep','','')],
 [('upper cassette closed (drawer joint)','','named; qualifier if closed at start')])
sc(23,'G','PASS (measured), but tag_05 leaf alignment starts 1.4 mm from passing',"Hang-tag bundles: pairs aligned + in bundles CORE; 'strings at the top' unmeasured (notes: 180-deg flip undetected); pair identities arbitrary.",
 [('0,1,4,5,8,9,12,13,16,17,20,21,24,25,28,29',C,'count: any 4 aligned pairs per bundle region','FLAG-W','representative pair names'),
  ('2,6,10,14,18,22,26,30',D,'','','string in bundle'),('3,7,11,15,19,23,27,31',C,'keep 3 mm','FLAG-N(weak)','tag_05 4.4 mm, tag_09 5.6 mm at start: cannot loosen past ~4 mm')],
 [('strings/eyelets at the top edge (landmark order)','FLAG-W','named; currently unmeasured')])
sc(24,'L','PASS (measured)',"Bind two stacks + place beside array: encircles CORE; fixed destination footprints loosened to 'beside the array'.",
 [('0-1',C,'region beside the array (either slot)','',''),('2-3',C,'keep','','')])
sc(25,'G','PASS (static from manifest: cover 7.5 mm, snaps snapped)',"Phone cover: 'to the right of the phone' unchecked (distance only); mechanism separates are second checks.",
 [('0',C,'respell: separated AND right of phone','FLAG-W','direction missing'),('1',C,'keep','','case opened'),('2',D,'','','bit lifted = implied by insert'),('3',D,'','','same meaning as 8'),('4-6',D,'','','"separate" = >5 mm off mated pose; distance is the geometric check'),('7',D,'','',''),('8',C,'keep (pose-verified)','','bit inserted')],
 [('cover right of phone','','see L1.0 respell')])
sc(26,'L','PASS (measured)',"Adapter plugged: plug state (receptacle-specific, pose-verified) is CORE; height/slot distance duplicate it.",
 [('0',C,'keep','',''),('1',D,'','','off floor implied'),('2',D,'','','same meaning as 0'),('3',D,'','','cable preservation'),('4',S,'','','released')])
sc(27,'L','PASS (measured)',"Band round stack + onto pile: encircles + tags in pile region CORE; rest DETAIL.",
 [('0',C,'keep','',''),('1',D,'','','round its middle'),('2-13',C,'keep','',''),('14-15',D,'','','together; implied by band'),('16',D,'','',''),('17',S,'','',''),('18-29',D,'','','existing bundles preservation')])
sc(28,'G','PASS (measured)',"Tape round wrist: pin snap CORE but a closed loop off the wrist also snaps; 'around the wrist' is proxied by housing distance/height.",
 [('0',C,'keep','',''),('1-2',D,'','FLAG-W','proxy for "around the wrist"')],
 [('encircles(measuring_tape, wrist_form) >= 0.9','FLAG-W','rod encircles exists in grader')])
sc(29,'G','WEAK (static: phone 0.085 m vs >=0.091 m, 6 mm; cover/bit start values unresolved)',"Phone/cloth/screwdriver set: 'slide left' has no direction and starts 6 mm from passing; 'move the cloth aside' unchecked.",
 [('0',C,'respell: phone left of chassis by >= one phone width','FLAG-W,FLAG-N(weak)','start 0.085 m'),('1',C,'keep','','set opened'),('2',C,'keep','','bit removed')],
 [('cloth moved aside (out of the work region)','','named')])
sc(30,'L','PASS (measured)',"15 domes snapped: domes are identical, sockets fixed per dome.",
 [('0-14',C,'any dome seated in each target socket','FLAG-W','identical domes pinned to sockets')])
sc(31,'G','PASS (measured; sleep end-state true at start -> PROCESS)',"Printer: drawer 'close it' unchecked; toner cover OPEN is gated though not in the instruction (a policy that closes it fails).",
 [('0',C,'keep','',''),('1',D,'','','implied by replacement seated'),('2',C,'keep','',''),('3',D,'','FLAG-W','video-incidental state gated'),('4',P,'','FLAG-N','asleep true at start')],
 [('first drawer closed (joint)','','named')])
sc(32,'L','PASS (measured)',"Camera on plate.",
 [('0',C,'keep','',''),('1',D,'','',''),('2-3',D,'','','plate preservation')])
sc(33,'U','PASS (measured)',"19 distinct keycaps snapped into their sockets (identities matter).",
 [('0-18',C,'keep','','')])
sc(34,'P','PASS (static: cards 0.41 m from pile)',"Stamp cards: 'stamped' (one impression per card) sits only in level2_checks; ink is not modelled.",
 [('0-1',C,'keep (pile + height = on pile)','',''),('2-3',C,'keep (paired with 0-1)','','card_2 height true at start (on unstamped stack)'),('4',D,'','',''),('5-6',C,'keep','','stamp on workbench; qualifier'),('7',D,'','',''),('8-9',S,'','',''),('10',D,'','',''),
  ('level2_checks_tri1:0-1',C,'return to L1 as a per-card stamped state','FLAG-U','CORE outcome held in L2; L1 goal cannot set it')])
sc(35,'L','PASS (measured)',"Camera inside bowl.",
 [('0',C,'keep','',''),('1-2',D,'','',''),('3',D,'','','bowl upright: preservation')])
sc(36,'G','PASS (measured; lay-flat height starts 3 mm from passing, conjunction holds it)',"Unplug middle adapter + lay left: direction 'left' unchecked; keep-others-inserted is CORE (instruction is about not disturbing).",
 [('0',C,'respell: clear of strip AND left of it','FLAG-W','direction missing'),('1',C,'keep','',''),('2',C,'keep (pose-verified)','',''),('3-4',C,'keep','','"leaving the other adapters inserted" named')],
 [('adapter left of strip','','see L1.0')])
sc(37,'G','PASS (static: screw joints loose)',"Three screws seated CORE; 'retrieve the fourth screw from the bowl' unchecked; screws pinned to holes.",
 [('0-2',D,'','','same meaning as 3-5'),('3-5',C,'any screw seated per hole','FLAG-W','interchangeable screws')],
 [('fourth screw out of the green bowl','','clip ends mid-action: CORE follows instruction')])
sc(38,'L','PASS (measured)',"Bottle upright in plate centre.",
 [('0',C,'keep','',''),('1',D,'','','same meaning as 0'),('2',C,'respell to tilt <= 25 deg','','top-landmark = upright'),('3',D,'','','')])
sc(39,'L','PASS (measured)',"Six fasteners inserted flush: snaps + flush distance CORE; fasteners pinned to holes (notes: any bijection).",
 [('0,2,4,6,8,10',C,'keep 3 mm (flush is named), any bijection','FLAG-W',''),('1,3,5,7,9,11',D,'','','implied by snap pose'),('12-17',D,'','','same targets via shell'),('18-29',C,'keep, any bijection','FLAG-W','')])
sc(40,'L','PASS (measured)',"Sweep 3 tissues + broom back on table.",
 [('0-2',C,'keep','',''),('3-4',D,'','',''),('5-6',C,'keep','','named, qualifier'),('7',D,'','','')])
sc(41,'L','UNKNOWN for distances (no poses for region targets); mechanism CORE false at start',"Screws: 'tighten the existing screw' is seated at start (history only); new screw seated + screw/driver brought to bracket CORE.",
 [('0',D,'','','same meaning as 4'),('1',C,'keep','','clip ends mid-action'),('2',C,'keep','','named'),('3',P,'','FLAG-N','seated at start'),('4',C,'keep','','')])
sc(42,'L','PASS (measured)',"Disassembly: frame_a-in-left-region is from the final frame, not the instruction; frame separation uses origin distance (0.263 m at start).",
 [('0-3',C,'keep','',''),('4',C,'desk region (left region = DETAIL)','',''),('5-11',C,'keep','',''),('12',C,'respell: frames not touching (min gap >= 10 mm)','FLAG-W','origin distance, 0.4 m from video')])
sc(43,'L','PASS (measured)',"Card into sleeve.",
 [('0',C,'keep (pocket test)','',''),('1',D,'','','centring')],[('align cards / open sleeve / press flat','PROCESS','')])
sc(44,'L','WEAK (static: fasteners 0.087-0.115 m vs >0.12-0.13 m)',"Optical pickup: unplugged/lifted/fasteners cleared CORE; fastener clearance starts 5-33 mm short of passing.",
 [('0',C,'keep','',''),('1',D,'','','same meaning as 6'),('2-5',C,'respell: outside the chassis footprint','FLAG-N(weak)','start 0.087-0.115 m'),('6',C,'keep','',''),('7',D,'','','same meaning as 0')],[('rotate for inspection','PROCESS','')])
sc(45,'P','PASS (static: device z 0.772, upright 1.0)',"Wipe device: all checks grade a hand-held tilted pose; the outcome (surfaces wiped) has no end-state measure.",
 [('0-2',P,'','FLAG-W','transient held pose; fails a policy that sets the device down')],
 [('top/front/rear wiped (coverage accumulator, wiped_with)','FLAG-U','no dirt state; L1 goal cannot set coverage')])
sc(46,'P','PASS (measured)',"Clip cards: 'fit clips along the slit' is proximity <= 55 mm (a clip lying beside the card passes); blank card named.",
 [('0',C,'keep','',''),('1',C,'any blank card','FLAG-W',''),('2-5',C,'needs a clip-on-card state','FLAG-W,FLAG-U','proximity is not attachment')],
 [('clips clamped on the card slit','FLAG-U','clip-to-paper attachment unsupported')])
sc(47,'L','PASS (measured)',"Unbox: flap open + items out of bag/box on table CORE; layout regions and pairwise gaps are video-specific.",
 [('0',C,'keep','',''),('1-6',C,'respell: not inside box/bag and not touching (gap > 0)','','video gaps 0.09-0.16 m'),('7-9',D,'','','video layout; keep "on table" as CORE z band')])
sc(48,'L','PASS (static: charger unplugged)',"Charger into 'an open socket': plug mated only to the third outlet (any open outlet should pass).",
 [('0',C,'any open outlet','FLAG-W','single mated socket'),('1',D,'','',''),('2',S,'','',''),('3-4',D,'','','preservation'),('5-6',D,'','','')])
sc(49,'L','PASS (measured)',"Lid unscrewed, flat, left of jar: 0.14 m separation is from the video.",
 [('0',D,'','','video distance'),('1',C,'keep','','flat on table'),('2',C,'respell: left half-plane of jar on table','',''),('3',C,'keep','','')])
sc(50,'G','PASS (measured)',"Camera face-up in bowl: face-up named but unchecked.",
 [('0',C,'keep','',''),('1',D,'','','')],[('camera face-up (lens axis tilt <= 25 deg)','','named')])

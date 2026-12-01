import json, csv, os
FX = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RW = os.path.dirname(FX)
st = {r[0]: r for r in csv.reader(open(f"{FX}/STATUS.tsv"), delimiter="\t")}
def before(s):
    try: r = json.load(open(f"{FX}/d/{s}/rs.json"))
    except Exception: return "no robust result"
    l1 = r.get("level1") or {}; fc = r.get("failing_checks") or {}
    bad = [m for m in (l1.get("margins") or []) if m.get("pass") is False]
    b = "; ".join(f"C{m['i']} {m['measure']} {m.get('value')} vs {m.get('op')} {m.get('threshold')}" for m in bad[:3])
    tr = f"trials {r.get('pass_frac')}" + (f" fail {list(fc)[:2]}" if fc else "")
    return (f"{r.get('verdict')}; ctl {l1.get('pass')}" + (f" [{b}]" if b else "") + f"; {tr}")[:330]
P = "pending re-run (v3h)"
G = ""  # GOAL rows: final left empty for fix4b
TASK = {
 "egoinfinity__063f1648ccfb4da4b8e02acc91acf566": "C0 b 'any mailer_' (no such prim, unmeasurable) -> list mailer_01..14",
 "egoinfinity__07720ed1360a4010bab1ce9783ae6c6d": "C0-C2 pencil region z +-7.5 -> +-10.5 mm (box was exactly 2 pencil layers; count 12->6 with cartons moving <0.4 mm)",
 "egoinfinity__2e22c742133f4828a66e53838d0c9179": "C3 drawer_slide a 'paper_tray' (resolved to Root, unmeasurable) -> '/root/Robots/Root_2' (manifest joint path); off-surface check already updated upstream after the last run",
 "egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382": "C0-C2 4 named cartons per mailer -> prefix carton_ count >=4 per mailer (rubric g: count interchangeable items)",
 "egoinfinity__GX011112_7a6367ded0f4": "C0 bag-in-carton 1.0 -> 0.8 (bags deformable; ctl 0.998 each)",
 "egoinfinity__GX011141_255317012516": "C0 strap(cloth)-in-bag 0.95 -> 0.8 (rubric soft tolerance)",
 "egoinfinity__GX011123_a4be891c2795": "C0 pouch-in-bag 0.95 -> 0.8 (both deformable 'bag')",
 "egoinfinity__77a9ce61eed145f58b82feb627697e8c": "C0 bags-in-bin 0.95 -> 0.8; C1/C2 bands(rope)-in-bag 0.9 -> 0.8 (rubric soft tolerance)",
 "egoinfinity__GX011418_8c1a94c4f948": "C3 count(screw on cover) -> DETAIL (wrong measure for a seated screw; fastening already CORE as cover_screw_1/2 seated)",
 "openaoe__raw_019fd4de-f012-4932-9118-43b18e95d500_seg_1__t0068": "C1 wire-end distance <=4 -> <=6 mm (goal 3.4 mm sat at the threshold; twist tightness not modelled)",
 "openaoe__raw_019fe5b7-c6c8-4c55-8432-31958e37b003_seg_3__t0251": "C8 off-surface match '*' + exclude dome_mount_rest (twin body with no stage prim made the control unmeasurable)",
 "eval_1__89871d57bd354d3d9b49e240e5799bf4": "C0 bowl AABB (top 1 cm below an upright bottle's origin) -> white_bowl-frame footprint, z floor..rim+3 cm",
 "eval_2__0d3b710aee3549fdbae12dd42991c409": "C0 bowl AABB -> white_bowl-frame footprint, z floor..rim+3 cm (same as 89871d57)",
 "eval_4__56453280386540de83c5764a52fc36da": "C0 bowl AABB -> white_bowl-frame footprint, z floor..rim+3 cm (same as 89871d57)",
 "eval_1__7b2a89199d3a45ef816765bb3b37e63d": "C1,C3 'upright<=25deg' (= lying flat) -> on edge |cos|<=0.4226 (b646/7ef6 family; goal parts at 88-100 deg)",
 "eval_1__c65d2c082b594aaeb6931447547ec51b": "C1,C3 upright -> on edge |cos|<=0.4226 (goal parts 80-94 deg)",
 "eval_1__c780c43dde614942adbf2a3473188fe6": "C1,C3 upright -> on edge |cos|<=0.4226 (goal: 3 of 5 on edge, counts need 2 and 3)",
 "eval_1__d7a1059019d84201b88324c72c0efb75": "C1 upright -> on edge |cos|<=0.4226 (goal impellers 89-107 deg)",
 "eval_1__7ef6ee907b5d436ca9f98a8e27ea339d": "C1,C3 on-edge tolerance 15 -> 25 deg (|cos| 0.2588 -> 0.4226, rubric upright <=25 deg; goal |cos| 0.2-0.4)",
}
TASKGOAL = {
 "egoinfinity__GX011138_6080de17c2ab": "C0-C2 0.95 -> 0.8 (card paper, band cloth, zip bag: deformables); goal still GOAL_EDGE (card leaves bag under soft nudge)",
 "eval_1__e77b8baf86e146188f6bf05daa75271f": "C1,C3 upright -> on edge |cos|<=0.4226; goal then has 3 of 7 on edge (4 lean 48-51 deg), C3 needs 5",
 "eval_1__c5a56d60b76b446bb2d54b5832b5f32d": "C1,C3,C5 upright -> on edge |cos|<=0.4226; goal then fails C1 (3 of its 5 spools lie flat)",
}
CRASH = {"caryx__EM1-0340": "rss-pool-s13", "egoinfinity__GX011317_66eb489fb0a5": "rss-pool-s7",
         "openaoe__raw_019fe5e8-fa54-454d-ba74-57a2abc9416e_seg_1__t0043": "rss-pool-s4",
         "egoinfinity__3d41b9b461644bd4a038e086870be6b6": "rss-fix-l4b"}
TOOLB = ("robust b0 baseline (level2 --start-state goal, before any perturbation) already fails while the level1 control on "
         "the same goal passes: {} -> goal applied differently in level2 than level1; trials meaningless")
TOOL = {
 "egoinfinity__GX011514_ebad87155ecd": "bin_cup_01-stack_02_cup_3 0.262 m in b0 vs 0.014 m in control",
 "eval_1__0e4b68eb71d54302b98ad51141db9f58": "adapter 0.252 m from outlet, unplugged in b0 vs 0.030 m plugged in control",
 "eval_1__08de7af01bc34bdaa46cb6bc0b5fe7b4": "5 -> 2 parts in compartment 3 in b0 (part_2 then flies 50-79 m)",
 "eval_1__b786b02b7140455399d4c08c0adf72cb": "parts 2,3 in yellow_bin_2: 0 in b0 vs 2 in control",
 "eval_1__535f7809e01f43448f6ff90ecf687f8a": "3 vs 4 tissues in dustpan at b0 baseline",
 "egoinfinity__raw_81aae0002258": "4 vs 5 chains in the pouch at b0 baseline",
 "egoinfinity__Video_2ae6b9e2dcfc": "desk-region count fails at b0 baseline (4/4 in control)",
 "egoinfinity__GX011344_ad9df9166d11": "sack count fails at b0 baseline; colander stacks then fly 2-39 m",
 "openaoe__raw_019fea0b-93d7-4d59-9171-d177b67c5ade_seg_4__t0223": "membrane_seat not snapped at b0 baseline (snapped in control)",
 "openaoe__raw_019ff576-d46e-433b-b21e-4129a14f999f_seg_3__t0127": "screw joints not all loose at b0 baseline (4/4 in control)",
 "openaoe__raw_019ff582-3b33-41cf-a554-8af1e6d74009_seg_3__t0118": "flex_connector not plugged at b0 baseline (plugged in control)",
 "openaoe__raw_019ff5a6-2903-4308-a2b3-eae2e289cdf8_seg_4__t0275": "cap snap / O-ring distances fail at b0 baseline (pass in control)",
}
MECH = {
 "openaoe__raw_019fd4f6-25db-422b-85d3-6c34d2ccd4ef_seg_1": ("FAIL", "shell_snap 15 N and battery_cover_snap 8 N break under the 0.5 m/s^2 shake (s1, s2) with zero displacement (inertial load < 0.05 N on 4-85 g parts)"),
 "openaoe__raw_019ff4e1-f694-41ed-9798-e37370e9c935_seg_3__t0120": ("FAIL", "cover_snap 10 N separates under every nudge; max nudge force on housing 0.19 kg + dome 0.048 kg is <= 7 N (m(g+20))"),
 "egoinfinity__1728162195264631806c146fca9ceee8": ("FAIL", "front_base_lock 18 N separates under 3 of 3 nudges (0.9 mm achieved); max nudge force front_base 0.19 kg + shell 0.11 kg <= 9 N; b0 control trial not judged"),
 "openaoe__raw_019feb3f-1626-4896-9178-b37c1aae753a_seg_1__t0036": ("FAIL", "drill direction_switch slides from +2.0 mm to -1.4..-2.0 mm (other side) under 3-5 mm nudges: the switch has no detent/friction hold"),
 "egoinfinity__32d4b50a61564c508ecc22004b384c0d": ("PASS", "divider_1_snap 12 N lets go under a nudge (divider 39 mm) though max nudge force on divider 0.082 kg + base 0.12 kg is <= 6 N"),
 "openaoe__raw_019fda41-f89e-4750-ba87-3a523551ade6_seg_4__t0171": ("PASS", "front_snap 10 N / rear_snap 15 N / divider snaps 12 N separate under nudges whose max force (0.07-0.16 kg parts) is <= 7 N"),
 "openaoe__raw_019fea63-a9c1-4026-9760-d1accc9d462d_seg_1__t0128": ("PASS", "carrier_screw_3 (threaded) unthreads and flies 23 mm under a nudge whose force cap on a 2 g screw is ~0.06 N: the thread is not self-locking"),
}
PHYS = {
 "openaoe__raw_019ff587-6976-441c-84f0-a190ddad8ae4_seg_3__t0265": ("FAIL", "cover_fit break 45 N; nudge force cap on chassis 1.4 kg + top_cover 0.65 kg is up to ~61 N, so a nudge can legitimately break the fit (not an exporter fault)"),
 "egoinfinity__Video_99e51808db3d": ("PASS", "UNSURE row: all 5 paper sheets leave the world-fixed tray-4 region together under one shake with no rigid-object motion: most likely the tray drawer slides (no detent, as b80fb5cc printer slide); passes 8/9"),
}
PASSNC = {  # borderline rows that pass L1 and whose check is right: no change
 "egoinfinity__GX011212_d29fc8bb7779": "reel -13.67 vs <=-13.5 rad (97% wound); not clearly wrong; passes 8/9",
 "egoinfinity__Video_29e31944af9f": "a bolt rolls 9 mm out of the seat region in 1 of 9; region right; passes",
 "egoinfinity__Video_803b6d61aa2a": "bolted frames part 15 mm under one nudge (physics); check right; passes",
 "openaoe__raw_019fd6be-f4e2-43f6-a215-82a189196bc9_seg_1__t0000": "one clip 2.5 mm past 45 mm in 1 of 9; passes",
 "openaoe__raw_019ff48a-933f-4e40-aacc-3449083f6931_seg_1__t0000": "ribbon connector re-plugs in 1 of 9; passes",
 "reka__87721617-f096-41f3-8f18-6fb3bb3f5327__t0106": "workpiece slides 6 mm under one shake (physics); passes",
}
REAL = {"eval_1__a176627b349448d986a061aa612e60ba": "collect fragments 'into a receiving hand': no hand is modelled; the only resting states off the table are the floor, so the goal can never satisfy 'outside table' without violating the scene"}
DEC = {"egoinfinity__raw_88898040dccf": "C1 measures tie-in-card containment (0/2) where the rubric says encircles, but hair_tie_1/2 are not rod bodies in the bundle (rods are spare_tie_*/packed_tie_*): needs a name/measure decision (NEEDS_NAME)"}
GOALNOTE = {
 "egoinfinity__5c4a7756929b483c8b1c59e1b05bf7ad": "also: off-surface match '*' group has 29 twin bodies (clasp_pile_*) without stage prims (unmeasurable) - TOOL/NEEDS_NAME, not editable without guessing names",
 "openaoe__raw_019feb95-354e-4a98-94d3-a0ebcebf02b2_seg_1__t0000": "only loose_packaging ends below floor+0.03 m (off-surface 263/264)",
 "openaoe__raw_019febea-0bcf-4eaf-843b-cf4ce3d08b1a_seg_4__t0161": "yellow_screwdriver rolls ~100 mm off the raised surface under 3 nudges (balanced in goal)",
 "egoinfinity__Video_f72a09b484d8": "both leg frames end on the floor (z 0.011) in the goal; place them on the table",
 "egoinfinity__6489ab8287034e47ba9271ea3e603992": "card origin on the bag boundary (1.0 -> 0.0 with 2-4 mm pin motion)",
 "egoinfinity__8cb448dca1cc4fecaf0c5cbfea548922": "pencil_096 sits at the open box end (7 mm move takes it out); push it in",
 "openaoe__raw_019fe473-d6cf-476e-9a4b-219e7cf5eae3_seg_1__t0000": "finished strip 0.47 m from the pile vs 'beside' 0.2 m",
 "openaoe__raw_019ffb05-efde-4423-83b2-4f0d5cf39cb2_seg_1__t0000": "pin bag 0.27 m from ring_05 vs 'beside' 0.2 m",
 "eval_4__raw_343c4d385157": "part_1 lies on its side (cos 0.04) in the goal",
 "egoinfinity__3da8c7b7b1f149b1946de8d18a06c743": "packed cartons stacked; box_08/09 topple 50-290 mm under nudge/shake",
 "egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d": "card-in-bag passes at b0 baseline then drifts out (goal edge)",
 "openaoe__raw_019ff614-6208-4d98-a3a9-e067718fd1a3_seg_7": "all CORE pass but level1 says not stable (goal unsettled)",
 "egoinfinity__fcf71dbdd2ef4d87811873388324f9e9": "goal not stable (control drifts 3.7 mm; rings jump out)",
 "egoinfinity__84d6a129f48e4aea8a256564a738e8db": "inner shell interpenetrates (flies 110 m in trials); 3 CORE fail",
}
for k in ("01a8c42dec46485ebcf424e7726480b7","08dbb2f20681410fbbb36beb44f3ab73","11ce18cdb8a4490cb3422dc2f4a5d7b9","14be285883214deb90247d3cda36956c","6e9caff270a641bd9271594f3c88bbd3"):
    GOALNOTE["egoinfinity__"+k] = "rice fill 0 in the goal (no scooped grains in the pan): needs a particle goal"
border = {r[0]: r[4] for r in csv.reader(open(f"{FX}/knife_edge_sensitive_class_20261129T1850Z.tsv"), delimiter="\t")}
rows = []
for s in open(f"{FX}/scope_all.txt").read().split():
    L1 = st.get(s, ["", "?"])[1]; b = before(s)
    if s in TASK: rows.append((s, "TASK", TASK[s], b, P, P))
    elif s in TASKGOAL: rows.append((s, "GOAL", "TASK edit by fix4a: " + TASKGOAL[s] + "; goal repair -> fix4b", b, "", G))
    elif s in CRASH: rows.append((s, "CRASH", f"retry once on a host other than {CRASH[s]} (trials/control produced no result)", b, P, P))
    elif s in TOOL: rows.append((s, "TOOL", "none (reported): " + TOOLB.format(TOOL[s]), b, "-", "EXCLUDED: NOT_READY (TOOL: level2 start-state goal differs from level1 control)"))
    elif s in MECH:
        o, ev = MECH[s]
        rows.append((s, "EXPORTER/MECHANISM", "none (exporter not edited): " + ev, b, f"L1 {o} (unchanged)",
                     "PASS (L1 holds; mechanism weak, reported)" if o == "PASS" else "EXCLUDED: NOT_READY (MECHANISM: joint/snap hold too weak for a seated part)"))
    elif s in PHYS:
        o, ev = PHYS[s]
        rows.append((s, "PHYSICS", "none: " + ev, b, f"L1 {o} (unchanged)", "PASS (no change)" if o == "PASS" else "EXCLUDED: NOT_READY (PHYSICS: nudge force exceeds the fit's break force)"))
    elif s in PASSNC: rows.append((s, border.get(s, "THRESHOLD"), "none: " + PASSNC[s], b, "L1 PASS (unchanged)", "PASS (no change)"))
    elif s in REAL: rows.append((s, "REAL", "none: " + REAL[s], b, "-", "EXCLUDED: REAL (receiving hand not modelled)"))
    elif s in DEC: rows.append((s, "TASK", "none (DECISION): " + DEC[s], b, "-", "EXCLUDED: NOT_READY (TASK needs a name/measure decision; see DECISIONS)"))
    else:
        note = GOALNOTE.get(s, "goal does not meet CORE / goal edge" + (f" (borderline class {border[s]})" if s in border else ""))
        rows.append((s, "GOAL", "-> fix4b: " + note, b, "", G))
rows.append(("eval_1__898c69aef4b543dd83b519b8462f6d53", "MISNAMED", "copied v3/898c69aef4b543dd83b519b8462f6d53/task.json -> v3/eval_1__898c69ae.../ ; l2op asked to fix the STATUS row and requeue", "SID_MISNAMED (no v3 task under the eval sid)", "-", "handed to l2op"))
rows.append(("eval_4__raw_7543ceeac700", "MISNAMED", "copied v3/raw_7543ceeac700/task.json -> v3/eval_4__raw_7543ceeac700/ ; l2op asked to fix the STATUS row and requeue", "SID_MISNAMED (no v3 task under the eval sid)", "-", "handed to l2op"))
with open(f"{RW}/FIX4.tsv", "w") as f:
    f.write("sid\tclass\tchange made\tbefore (failing check + value)\tafter (L1 result, trials held)\tfinal\n")
    for r in rows: f.write("\t".join(x.replace("\t", " ").replace("\n", " ") for x in r) + "\n")
from collections import Counter
print(len(rows), Counter(r[1] for r in rows))

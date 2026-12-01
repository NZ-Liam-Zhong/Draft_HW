"""fix4a TASK edits. Reads fx4/d/<sid>/task.json (fresh bucket copy), backs up to rewrite/v3_pre_fix4/<sid>/task.json,
writes fx4/out/<sid>/task.json, appends edit log rows to fx4/edits.tsv. Only names already in the task/manifest are used."""
import json, os, shutil, copy, sys
FX = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RW = os.path.dirname(FX)
LOG = []
def load(s): return json.load(open(f"{FX}/d/{s}/task.json"))
def save(s, t, old):
    b = f"{RW}/v3_pre_fix4/{s}"; os.makedirs(b, exist_ok=True)
    if not os.path.exists(f"{b}/task.json"): open(f"{b}/task.json", "w").write(json.dumps(old, indent=1))
    o = f"{FX}/out/{s}"; os.makedirs(o, exist_ok=True)
    t.setdefault("fix4", []); 
    open(f"{o}/task.json", "w").write(json.dumps(t, indent=1))
def log(s, i, old, new, why): LOG.append((s, str(i), json.dumps(old)[:600], json.dumps(new)[:600], why))
def C(t): return t["success"]["checks"]

def edit(s, fn):
    t = load(s); old = copy.deepcopy(t); fn(s, t); save(s, t, old)

def f_063f(s, t):
    c = C(t)[0]; o = copy.deepcopy(c)
    c["args"]["check"]["args"]["b"] = [f"mailer_{i:02d}" for i in range(1, 15)]
    c["note"] = "fix4: 'any mailer_' is not a prim (unmeasurable); b = the 14 task-object mailers mailer_01..mailer_14 (any of them)"
    log(s, 0, o, c, "unmeasurable target 'any mailer_' -> explicit list of the task's mailer_01..14")
    t["fix4"] = [c["note"]]

def f_0772(s, t):
    for i in (0, 1, 2):
        c = C(t)[i]; o = copy.deepcopy(c)
        c["args"]["check"]["args"]["region"]["z_range"] = [-0.0105, 0.0105]
        c["note"] = ("fix4: z_range +-7.5 -> +-10.5 mm: the old box was exactly two pencil layers (2 x 7.5 mm), so "
                     "full_object containment dropped 12->6 with the cartons moving <0.4 mm (shake); a pencil lying on top "
                     "of a carton (centre >= ~11 mm, top >= 15 mm) is still outside")
        log(s, i, o, c, "region z too thin for settled pencils (THRESHOLD row)")
    t["fix4"] = [C(t)[0]["note"]]

def f_2e22(s, t):
    c = C(t)[3]; o = copy.deepcopy(c)
    c["args"]["a"] = "/root/Robots/Root_2"
    c["note"] = ("fix4: joint 'drawer_slide' was unmeasurable via 'paper_tray' (grader: name resolves to /root/Robots/Root; "
                 "the manifest joint is /root/Robots/Root_2/drawer_slide) -> a = that articulation path")
    log(s, 3, o, c, "joint path: paper_tray resolved to the wrong articulation (unmeasurable)")
    t["fix4"] = [c["note"], "the off-surface check (now floor + 0.03 m) was updated upstream 2026-11-28 23:47 after the last run; the old run failed only on it (paper_stack_core 0.453 < old 0.658)"]

def f_6dd5(s, t):
    for i, mb in ((0, "mailer_07"), (1, "mailer_06"), (2, "mailer_05")):
        c = C(t)[i]; o = copy.deepcopy(c)
        c["args"].pop("items"); c["args"]["prefix"] = "carton_"
        c["note"] = f"fix4: rubric (g) count, not names: any 4 interchangeable brown cartons in {mb} (was 4 named cartons)"
        log(s, i, o, c, "per-item carton names for an interchangeable group -> prefix count per mailer")
    t["fix4"] = [C(t)[0]["note"]]

def soft(idx_list, why, inner=True):
    def f(s, t):
        for i in idx_list:
            c = C(t)[i]; o = copy.deepcopy(c)
            tgt = c["args"]["check"] if (inner and c["measure"] == "count") else c
            tgt["value"] = 0.8
            c["note"] = "fix4: soft body in a region/container = >= 0.8 of vertices (rubric v3 tolerance table); " + why
            log(s, i, o, c, "soft-body containment threshold above the rubric's 0.8")
        t["fix4"] = [C(t)[idx_list[0]]["note"]]
    return f

def f_GX011418(s, t):
    c = C(t).pop(3); o = copy.deepcopy(c)
    c = dict(c); c.pop("tier", None); c["note"] = ("fix4: moved to DETAIL: 'on' (resting support) is the wrong measure for a "
        "seated screw, and the fastening is already CORE as cover_screw_1/2 seated (manifest: cover_screw_1 binds cover+screw, cover_screw_2 cover+screw_2); rubric (g)")
    t.setdefault("detail_checks", []).append(c)
    log(s, 3, o, "MOVED_TO_DETAIL", "duplicate meaning (screws fastened) with an unsuitable measure")
    t["fix4"] = [c["note"]]

def f_019fd4de(s, t):
    c = C(t)[1]; o = copy.deepcopy(c)
    c["value"] = 0.006
    c["note"] = ("fix4: twisted together = stripped ends within ~2 conductor diameters (6 mm); the goal sits at 3.4 mm, 0.6 mm "
                 "under the old 4 mm, and 3-5 mm nudges give 4.5-5.1 mm with the twist intact (twist tightness not modelled)")
    log(s, 1, o, c, "threshold right at the goal value")
    t["fix4"] = [c["note"]]

def f_019fe5b7(s, t):
    i = [k for k, c in enumerate(C(t)) if c.get("name") == "no_object_off_surface"][0]
    c = C(t)[i]; o = copy.deepcopy(c)
    c["args"]["exclude"] = ["dome_mount_rest"]
    c["note"] = (c.get("note", "") + " | fix4: exclude dome_mount_rest (a twin body with no prim in the stage: the match '*' "
                 "group was unmeasurable, which failed the control)")
    log(s, i, o, c, "off-surface group unmeasurable (twin body without a stage prim)")
    t["fix4"] = ["exclude dome_mount_rest from the generic off-surface group"]

BOWL = {"eval_1__89871d57bd354d3d9b49e240e5799bf4": ("gum_bottle", [-0.1055, -0.1055, 0.1055, 0.1055], [-0.0192, 0.045]),
        "eval_2__0d3b710aee3549fdbae12dd42991c409": ("gum_container", [-0.115, -0.115, 0.115, 0.115], [-0.021, 0.05]),
        "eval_4__56453280386540de83c5764a52fc36da": ("gum_container", [-0.106, -0.106, 0.106, 0.106], [-0.021, 0.05])}
def f_bowl(s, t):
    a, xy, z = BOWL[s]; c = C(t)[0]; o = copy.deepcopy(c)
    c["args"]["b"] = {"frame": "white_bowl", "xy_ranges": xy, "z_range": z,
                      "convention": "world-axis offsets [x0,y0,x1,y1] / [z0,z1] from frame body origin (as eval_1__b786)"}
    c["note"] = ("fix4: the bowl's own AABB tops out 1 cm below the origin of an upright bottle resting on the bowl floor "
                 "(rigid origin test -> 0 for any upright placement); region = the bowl footprint (its AABB, doab_info "
                 "bowl origin) with z from the bowl floor to ~3 cm above the rim (a bottle standing on the rim, origin "
                 ">= +6 cm, or beside the bowl stays outside) - precedent eval_1__b786 z headroom above the rim")
    log(s, 0, o, c, "container box below the mated (upright, in-bowl) origin")
    t["fix4"] = [c["note"]]

ONEDGE = {"measure": "upright", "args": {"unsigned": True}, "op": "<=", "value": 0.4226}
ONEDGE_NOTE = ("fix4: upright for these flat discs/hubs/components = standing on edge (as b646/7ef6, FIX3): thin axis (local +z) "
               "within 25 deg of horizontal, |cos| <= 0.4226 (rubric 'upright <= 25 deg'); the old '<= 25 deg' meant lying "
               "flat, and every goal in this family stands the parts on edge")
def f_onedge(idx):
    def f(s, t):
        for i in idx:
            c = C(t)[i]; o = copy.deepcopy(c)
            c["args"]["check"] = copy.deepcopy(ONEDGE); c["note"] = ONEDGE_NOTE
            log(s, i, o, c, "'upright <= 25 deg' meant lying flat; goal stands parts on edge")
        t["fix4"] = [ONEDGE_NOTE]
    return f

E = {
 "egoinfinity__063f1648ccfb4da4b8e02acc91acf566": f_063f,
 "egoinfinity__07720ed1360a4010bab1ce9783ae6c6d": f_0772,
 "egoinfinity__2e22c742133f4828a66e53838d0c9179": f_2e22,
 "egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382": f_6dd5,
 "egoinfinity__GX011112_7a6367ded0f4": soft([0], "hardware bags are deformable ('bag'); control 0.998 each vs the old 1.0"),
 "egoinfinity__GX011138_6080de17c2ab": soft([0, 1, 2], "card (paper), band (cloth) and zip bag (bag) are deformables; zip bag in mailer 0.93 vs old 0.95", inner=False),
 "egoinfinity__GX011141_255317012516": soft([0], "the strap is cloth; control 0.976, soft nudges 0.93-0.94 vs old 0.95", inner=False),
 "egoinfinity__GX011123_a4be891c2795": soft([0], "pouches and bags are deformables ('bag')"),
 "egoinfinity__77a9ce61eed145f58b82feb627697e8c": soft([0, 1, 2], "bags ('bag') and rubber bands ('rope') are deformables"),
 "egoinfinity__GX011418_8c1a94c4f948": f_GX011418,
 "openaoe__raw_019fd4de-f012-4932-9118-43b18e95d500_seg_1__t0068": f_019fd4de,
 "openaoe__raw_019fe5b7-c6c8-4c55-8432-31958e37b003_seg_3__t0251": f_019fe5b7,
 "eval_1__89871d57bd354d3d9b49e240e5799bf4": f_bowl, "eval_2__0d3b710aee3549fdbae12dd42991c409": f_bowl,
 "eval_4__56453280386540de83c5764a52fc36da": f_bowl,
 "eval_1__7b2a89199d3a45ef816765bb3b37e63d": f_onedge([1, 3]),
 "eval_1__c65d2c082b594aaeb6931447547ec51b": f_onedge([1, 3]),
 "eval_1__c780c43dde614942adbf2a3473188fe6": f_onedge([1, 3]),
 "eval_1__e77b8baf86e146188f6bf05daa75271f": f_onedge([1, 3]),
 "eval_1__d7a1059019d84201b88324c72c0efb75": f_onedge([1]),
 "eval_1__c5a56d60b76b446bb2d54b5832b5f32d": f_onedge([1, 3, 5]),
 "eval_1__7ef6ee907b5d436ca9f98a8e27ea339d": f_onedge([1, 3]),
}
if __name__ == "__main__":
    for s, fn in E.items(): edit(s, fn)
    with open(f"{FX}/edits.tsv", "w") as f:
        f.write("sid\tcheck_idx\told\tnew\treason\n")
        for r in LOG: f.write("\t".join(x.replace("\t", " ") for x in r) + "\n")
    print(len(E), "tasks edited,", len(LOG), "check edits")

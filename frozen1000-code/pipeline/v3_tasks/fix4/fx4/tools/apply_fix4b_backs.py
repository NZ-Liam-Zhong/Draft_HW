import json, os, copy, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_fix4 as A
def f_5896(s, t):
    for i in (0, 1):
        c = A.C(t)[i]; o = copy.deepcopy(c)
        c["args"]["check"]["args"]["b"]["z_range"] = [0.008, 0.28]
        c["args"]["check"]["args"]["b"].pop("note", None)
        c["note"] = ("fix4: z_range [0.7,1.0] ('inferred from the items start heights +-0.15 m') -> [0.008,0.28], the surface-relative "
                     "z of this task's own DETAIL checks for the same box ranges (precedent 347354, FIX3); no goal can reach the old band")
        A.log(s, i, o, c, "region z band inferred from start heights (unreachable); same fix as 347354")
    t["fix4"] = [A.C(t)[0]["note"]]
def f_feb95(s, t):
    i = [k for k, c in enumerate(A.C(t)) if c.get("name") == "no_object_off_surface"][0]
    c = A.C(t)[i]; o = copy.deepcopy(c)
    c["args"]["exclude"] = ["loose_packaging"]
    c["note"] = c.get("note", "") + (" | fix4: exclude loose_packaging (a background deformable already on the floor at start, "
                                     "probe AABB z 0.001-0.0095 m; it failed the check at start and in every goal)")
    A.log(s, i, o, c, "off-surface group counted an object that starts on the floor")
    t["fix4"] = ["exclude loose_packaging (on the floor at start) from the generic off-surface group"]
def f_c5a5(s, t):
    c = A.C(t)[1]; o = copy.deepcopy(c)
    pre = [n for n in c["args"]["items"] if any(k in n for k in ("asset_0024", "asset_0025", "asset_0026"))]
    assert len(pre) == 3, pre
    c["args"]["items"] = [n for n in c["args"]["items"] if n not in pre]; c["value"] = len(c["args"]["items"])
    c["note"] = ("fix4 (2nd edit, from fix4b probe): C1 counts the spools the task moves (on edge, local +z); asset_0024-26 are "
                 "pre-placed at start with thin axis local Y (63x35x72 mm AABB) -> their on-edge state is preservation, moved to DETAIL")
    d = {"measure": "count", "args": {"items": pre, "check": {"measure": "upright", "args": {"local_axis": [0, 1, 0], "unsigned": True},
         "op": "<=", "value": 0.4226}}, "op": ">=", "value": 3, "hold_s": 1.0,
         "note": "fix4: pre-placed spools stay on edge (thin axis local Y within 25 deg of horizontal); unnamed preservation = DETAIL"}
    t.setdefault("detail_checks", []).append(d)
    A.log(s, 1, o, c, "pre-placed spools with a different thin axis were read as lying flat; C1 -> moved spools only, pre-placed -> DETAIL")
    t["fix4"] = (t.get("fix4") or []) + [c["note"]]
E = {"egoinfinity__58962f95c32e4f31bd705747fd524d90": f_5896,
     "openaoe__raw_019feb95-354e-4a98-94d3-a0ebcebf02b2_seg_1__t0000": f_feb95,
     "eval_1__c5a56d60b76b446bb2d54b5832b5f32d": f_c5a5}
for s, fn in E.items(): A.edit(s, fn)
with open(f"{A.FX}/edits.tsv", "a") as f:
    for r in A.LOG: f.write("\t".join(x.replace("\t", " ") for x in r) + "\n")
print("ok", len(A.LOG))

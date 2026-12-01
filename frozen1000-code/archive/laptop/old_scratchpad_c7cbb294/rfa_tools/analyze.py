"""Rigid-fallback audit (read-only): for each current eval package, every soft object that is represented rigid.
Inputs: red/<scene_id>.json.gz (reduce.py output), release.tsv (scene_id, last release). Output: rows JSON."""
import gzip, json, re, sys, glob, os

SOFT_TYPES_RIGID = {"rigid", "granular", "articulated", "static", "fluid", "liquid", None, ""}
MOVE_MEASURES = {"containment", "distance", "upright", "height", "pose", "position", "orientation", "relative_pose",
                 "on_top", "ontop", "inside", "fold", "folded", "coverage", "flat", "flatness", "shape"}

rel = {}
for l in open(sys.argv[2]):
    p = l.rstrip("\n").split("\t")
    rel[p[0]] = p[1]


def J(F, k):
    try:
        return json.loads(F[k]) if k in F else None
    except Exception:
        return None


def words(s):
    return set(re.findall(r"[a-z]+", s.lower()))


rows, pk = [], []
for f in sorted(glob.glob(os.path.join(sys.argv[1], "*.json.gz"))):
    sid = os.path.basename(f)[:-8]
    try:
        d = json.load(gzip.open(f))
    except Exception as e:
        pk.append({"id": sid, "error": str(e)})
        continue
    F = d["files"]
    td = J(F, "task_definition.json") or {}
    rf_file = J(F, "original/rigid_fallback.json") or {}
    man = J(F, "original/native_package/isaac/manifest.json") or J(F, "original/current_task/task.json") or {}
    cur = J(F, "original/current_task/task.json") or {}
    cond = J(F, "original/current_task/task_conditions.json") or {}
    trss = J(F, "doab/task_rss.json") or {}
    bs = J(F, "BENCHMARK_STATUS.json") or {}
    binds = td.get("native_object_bindings") or {}
    mobj = {o.get("id"): o for o in (man.get("objects") or []) + (cur.get("objects") or []) if isinstance(o, dict)}
    fb = {}
    for o in td.get("rigid_fallback") or []:
        fb.setdefault(o.get("object_id"), []).append("task_definition.rigid_fallback: " + str(o.get("reason"))[:120])
    for o in rf_file.get("objects") or []:
        oid = o.get("object_id") or next((c.get("object_id") for c in o.get("changes") or []), None)
        fb.setdefault(oid, []).append("original/rigid_fallback.json: " + str((o.get("changes") or [{}])[0].get("reason"))[:120])
    # soft objects bound without a deformable (rigid in the stage) but not listed as fallback
    for oid, b in binds.items():
        spt = b.get("source_physics_type")
        if spt not in SOFT_TYPES_RIGID and not b.get("deformable") and oid not in fb:
            fb.setdefault(oid, []).append(f"soft ({spt}) bound rigid, no deformable binding, not in a fallback list")
    # manifest soft objects with no binding info at all (older packages): look at the stage text
    if not binds:
        conv = J(F, "original/deformable_conversion.json") or {}
        convd = {o.get("object_id") for o in conv.get("objects") or [] if o.get("target")}
        notc = {(o.get("object_id") if isinstance(o, dict) else o) for o in conv.get("not_converted") or []}
        dsub = set(((J(F, "doab/doab_info.json") or {}).get("deformable_subjects") or {}).keys())
        for oid, o in mobj.items():
            spt = o.get("physics_type")
            if spt in SOFT_TYPES_RIGID:
                continue
            if oid in convd and oid not in notc:
                continue
            if oid in dsub:
                continue
            fb.setdefault(oid, []).append(f"soft ({spt}) in manifest; no 6.2 conversion, not a doab deformable subject"
                                          + ("; in not_converted" if oid in notc else ""))
    pk.append({"id": sid, "n": len(fb), "soft_objects": bs.get("soft_objects"), "has_td": bool(td)})
    if not fb:
        continue
    # task material
    texts = []
    for k in ("task", "robot_task_instruction"):
        if td.get(k):
            texts.append(("task", td[k]))
    for k in ("task", "success_criteria"):
        if man.get(k):
            texts.append((f"manifest.{k}", man[k]))
    if cond.get("task"):
        texts.append(("conditions.task", cond["task"]))
    for s in cond.get("stages") or []:
        for k in ("action", "success_condition"):
            if s.get(k):
                texts.append((f"stage.{k}", s[k]))
    for s in td.get("original_final_success_conditions") or []:
        texts.append(("final_success", s))
    goals = list(td.get("original_goals") or [])
    mg = man.get("goal")
    goals += [mg] if isinstance(mg, dict) else [g for g in (mg or []) if isinstance(g, dict)]
    preds = ((td.get("success_conditions") or {}).get("all_scene_predicates") or [])
    succ = trss.get("success")
    checks = (succ.get("checks") if isinstance(succ, dict) else succ) or trss.get("checks") or []
    checks = [c for c in checks if isinstance(c, dict)]
    roots = {k: v.get("asset_root") for k, v in binds.items() if v.get("asset_root")}
    for k, v in ((J(F, "doab/doab_info.json") or {}).get("objects") or {}).items():
        if isinstance(v, dict) and v.get("asset_root"):
            roots.setdefault(k, v["asset_root"])
    for k, t in d["usdz"].items():
        if k.endswith("inspection.packaging.usda"):
            for m in re.finditer(r'def Xform "(asset_\d+)" \(\s*customData = \{\s*string source_object_id = "([^"]+)"', t):
                roots.setdefault(m.group(2), "/World/" + m.group(1))
    init = trss.get("initial_state") or trss.get("initial_conditions") or []
    for oid, srcs in fb.items():
        o = mobj.get(oid) or {}
        b = binds.get(oid) or {}
        kind = b.get("source_physics_type") or o.get("physics_type") or "?"
        desc = (b.get("source_description") or o.get("description") or "")
        okind = f"{kind}: {desc[:70]}"
        A, B = [], []
        for g in goals:
            if not isinstance(g, dict):
                continue
            sub, obj = g.get("subject"), g.get("object")
            if sub == oid:
                A.append(f"goal {g.get('predicate')}({sub}, {obj})")
            elif obj == oid or oid in (g.get("objects") or []):
                B.append(f"goal {g.get('predicate')}({sub}, {obj})")
        for p in preds:
            a = p.get("args") or []
            if a and a[0] == oid:
                A.append(f"predicate {p.get('predicate')}({', '.join(map(str, a))})")
            elif oid in a[1:]:
                B.append(f"predicate {p.get('predicate')}({', '.join(map(str, a))})")
        root = roots.get(oid)

        def hit(v):
            sv = json.dumps(v)
            return f'"{oid}"' in sv or (root and (f'"{root}"' in sv or f'"{root}/' in sv))
        for i, c in enumerate(checks):
            ar = c.get("args") or {}
            m = c.get("measure")
            pa = c.get("pred_args") or []
            tag = f"check {i} {m}" + (f" [{c.get('predicate')}({', '.join(map(str, pa))})]" if pa else "")
            if (pa and pa[0] == oid) or (hit(ar.get("a")) and m != "mechanism_state"):
                A.append(tag)
            elif oid in pa[1:] or hit({k: v for k, v in ar.items() if k != "a"}):
                B.append(tag)
        for c in init if isinstance(init, list) else []:
            s = json.dumps(c)
            if f'"{oid}"' in s:
                B.append(f"initial {s[:100]}")
        T = []
        for src, t in texts:
            if oid in t:
                T.append((src, t))
        # natural-language mention: description head words in task text
        dw = [w for w in re.findall(r"[a-z]+", (desc or oid.replace("_", " ")).lower()) if len(w) > 3][:4]
        if not T:
            for src, t in texts:
                tw = words(t)
                if any(w in tw for w in re.findall(r"[a-z]+", oid.lower()) if len(w) > 3 and not w.isdigit()):
                    T.append((src, t))
                    break
        rows.append({"id": sid, "body": oid, "object_kind": okind, "sources": srcs, "A": A, "B": B,
                     "text": [f"{s}: {t[:300]}" for s, t in T[:4]], "release": rel.get(sid, "")})
json.dump({"rows": rows, "packages": pk}, sys.stdout, indent=1)

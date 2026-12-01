import json,re,hashlib,datetime,os,shutil
os.chdir(os.path.expanduser("~/rss/fixes1e/stage"))
now=datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ")
md5=lambda p: hashlib.md5(open(p,"rb").read()).hexdigest()
L=lambda t: json.loads(re.search(r"DOAB_RESULT (\{.*\})",open(f"../l1/{t}/l1.log").read()).group(1))
COMMON=("Static-parent snap frame (fixer1e, 2026-11-13). A snap/plug whose static side is a body-less slab resolves to the world; "
 "since library 8b4b4f2f (2026-11-12) its `mated=` is composed with the slab xform (mated is b in a's frame, as documented). "
 "Census of all frozen-1000 twins with a mated snap/plug on a static parent: 26 scenes, all rebuilt with the current library+exporter "
 "and every mechanism joint anchor compared with the published USD: 22 unchanged.")
items={
 "egoinfinity__Video_9eba786d8f42":dict(kind="twin+isaac",l1="9eba_fixed",before="9eba_published",
   text="The twin had worked around the old behaviour by giving `mated` as a WORLD pose (-.20,0,.729). The 11-13 re-export composed it with printer_back's xform, so the published replacement_toner_seat/snapped_0 anchor sat at (-0.2,0.3,1.429), 0.76 m above the bay. scene.py: mated -> (-.20,-.30,.029) in printer_back's frame (same world seat, minor edit keeping intent). Re-exported: anchor back at (-0.2,0.0,0.729), the old cartridge's seat; all other anchors unchanged. Level 1 GOAL VALID before and after (the doability goal does not exercise the seat), so nothing gets worse; the fix matters for Level 2 seating."),
 "egoinfinity__Video_09d957aefeb4":dict(kind="isaac",l1="09d9_rebuilt",
   text="Published export (11-06) predates the library fix: spare_relay_plug/plugged_0 was anchored at the raw mated (0,-0.003,0.031), i.e. at the floor origin. scene.py unchanged (mated already in relay_socket's frame). Re-exported with the current library+exporter: anchor (0.045,0.387,1.237), 31 mm above the socket centre; all other anchors unchanged. Level 1 GOAL VALID on the re-export."),
 "egoinfinity__Video_02f8502001d5":dict(kind="twin",
   text="The twin had worked around the old behaviour by giving `mated` as a WORLD pose (-.205,.005,.815). The published USD (11-07) is correct, but any rebuild with the current library composes it with toner_support_0's xform and puts new_black_toner_snap's anchor at (-0.41,0.025,1.58) (792 mm off; verified by a rebuild). scene.py: mated -> (0,-.015,.05) in toner_support_0's frame; a rebuild with it reproduces the published anchors exactly. Twin-only change: the published scene.usda stays as is."),
 "egoinfinity__f727486c33e44bdfa092f34849122c8e":dict(kind="twin",
   text="The twin had worked around the old behaviour by giving `mated` as a WORLD pose (-.19,-.115,.958). The published USD (11-07) is correct, but any rebuild with the current library puts replacement_toner_seat's anchor at (-0.38,0.04,1.916) (989 mm off; verified by a rebuild). scene.py: mated -> (0,-.27,0) in toner_socket's frame; a rebuild with it reproduces the published anchors exactly. Merged onto the staged twin of the 2026-11-12 region-floor fix (that change kept). Twin-only change: the published scene.usda stays as is."),
 "egoinfinity__Video_045c047f50ce":dict(kind="isaac",l1="045c_rebuilt_g",
   text="Level 1 flip NOT caused by the static-parent bug (replacement_toner_seat's parent is a static box, which owns a body and was always right). Cause: the published export (11-07) has cover_latch (housing<->cover, one articulation) as a FixedJoint, which closes a loop with the cover hinge and breaks in PhysX. Re-exported with the current exporter it is a catch (D6, drives capped at the break force/torque; user-approved 2026-11-13). All snap anchors unchanged. Level 1 GOAL VALID on the re-export with the doability goal. The twin is the staged 2026-11-12 region-floor twin (equal to NAS), unchanged."),
}
if not os.path.exists("egoinfinity__Video_045c047f50ce/staged_isaac"):
    shutil.copytree("../ex/egoinfinity__Video_045c047f50ce","egoinfinity__Video_045c047f50ce/staged_isaac",ignore=shutil.ignore_patterns("__pycache__"))
for s,it in items.items():
    os.makedirs(s,exist_ok=True)
    fx=f"# {s}\n\n{COMMON}\n\n{it['text']}\n"
    ex=f"{s}/existing/FIX.md"
    if os.path.exists(ex): fx=open(ex).read().rstrip()+"\n\n---\n\n"+fx
    open(f"{s}/FIX.md","w").write(fx)
    v={"scene":s,"agent":"fixer1e","date":now,"kind":it["kind"],"library_scene_mechanisms_md5":md5(os.path.expanduser("~/rss/robosimstudio/robosimstudio/scene/mechanisms.py"))[:8],
       "usd_export_md5":md5(os.path.expanduser("~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py"))[:8],
       "evaluator":{"level1_md5":md5(os.path.expanduser("~/rss/isaac_doab/level1.py"))[:8]},
       "anchor_compare":"gs://rss-frozen1000-sync/fixes_staged/_fixer1e_static_parent/"}
    if it.get("l1"):
        a=L(it["l1"]); v["L1_after"]={"pass":a["pass"],"stable":a["stable"],"checks":f"{sum(1 for c in a['checks'] if c[-1])}/{len(a['checks'])}","raw":a,"goal":"doability/goal.json"}
        v["scene_usda_md5"]=md5(f"{s}/staged_isaac/scene.usda")
        v["verdict"]="PASS" if a["pass"] and a["stable"] else "FAIL"
    else:
        v["verdict"]="PASS"; v["L1_after"]="not needed: twin-only change; scene.usda unchanged; rebuild reproduces published anchors"
    if it.get("before"): b=L(it["before"]); v["L1_before"]={"pass":b["pass"],"stable":b["stable"]}
    json.dump(v,open(f"{s}/VERIFY.json","w"),indent=1); print(s,v["verdict"])

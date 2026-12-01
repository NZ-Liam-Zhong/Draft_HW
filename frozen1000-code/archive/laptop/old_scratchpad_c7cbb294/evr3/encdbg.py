import sys, json
from pathlib import Path
sys.path.insert(0, sys.argv[1]); import level1
app = level1.start_app()
import doab_eval as de
C = Path("/home/test/rss/isaac_doab/regress/cases"); sid = "egoinfinity__8b05e381eb0b419486478931465e9359"
b, t = C/sid/f"{sid}__isaac", C/sid/f"{sid}__level1_enc"
man = json.loads((b/"manifest.json").read_text()); st = level1.open_stage(b/man["stage"], use_context=False)
sc = de.Scene(b, t, st, twin_info=de.load_twin_info(t, bundle=b), physx=None, manifest=man)
for a, bb in [("black_bundle_band","black_bundle"),("white_bundle_1_band","white_bundle_1")]:
    r = sc.measure({"measure":"encircles","args":{"a":a,"b":bb,"axis":"auto"},"op":">=","value":0.9})
    print("ENCDBG", a, r["value"], json.dumps(r["detail"])[:400])
    print("ENCDBG aabb", bb, [list(map(lambda v: round(float(v),4), x)) for x in sc.aabb(bb)], "band z", [round(float(p[2]),4) for p in sc.link_origins(a)][:12])
app.close()

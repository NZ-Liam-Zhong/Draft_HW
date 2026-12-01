# Re-run the (patched) validator on finished results whose only failure was validation; update status.json.
import json, sys, glob
sys.path.insert(0, "/opt/rss/r2/rss_real2sim_pipeline/rss_isaac_export"); import validate as V
for st in glob.glob(sys.argv[1] + "/results/*/status.json"):
    j = json.load(open(st)); i = j.get("isaac") or {}
    if i.get("validation_ok") is not False: continue
    d = st.rsplit("/", 1)[0]; r = V.validate(d + "/isaac/scene.usda")
    print(d.rsplit("/", 1)[1], r["ok"], r["errors"][:2])
    if r["ok"]:
        json.dump(r, open(d + "/isaac/validation.json", "w"), indent=2); i["validation_ok"] = True
        json.dump(j, open(st, "w"), indent=2)

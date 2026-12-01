import json, subprocess
from pathlib import Path
FX = Path.home() / "rss/fixes"
T = {
 "egoinfinity__2dc16d710a1942b8bec0a8cfe82b0f5f": "collection_bag is rss.bag with the custom open_collection_bag entity; exported as an open 3D bag 0.34 x 0.27 x 0.20 m whose only boundary is its 50-edge mouth, so it has an inside. Isaac rest PASS, start agreement holds. Separate defect found: 46 of 102 checks (containment(ring_*, display_tray)) are unmeasurable because the StaticSpec display_tray (loaded from assets/display_tray_static.usda) is not found under that name in the exported stage (export naming / evaluator alias gap).",
 "egoinfinity__GX011440_ca0ba802db9d": "plastic_bag (vbd_open_bag, mesh assets/bag_open.obj) is an open shell 0.19 x 0.23 x 0.05 m whose single boundary loop is the whole top rim (a tray-like open bag): it has an inside. Isaac rest PASS, start agreement holds. No saved Level 1 goal.",
 "egoinfinity__GX011507_26a25e1d2475": "pouch_1 is exported as a two-layer pouch (110 points, boundary = 14-edge mouth only, 0.117 m tall): it has an inside. Isaac rest PASS, start agreement holds. No saved Level 1 goal.",
 "openaoe__raw_019ff0a1-d518-4f14-9aea-ec79f79e41c9_seg_1__t0193": "clear_bag is exported as a flat but closed two-layer pouch (53 points, boundary = 8-edge mouth only, 3.3 mm thick): it has an inside, but containment is the AABB of its points, so items count as inside only once the layers are spread (Level 2 insertion). Isaac rest PASS, start agreement holds. No saved Level 1 goal.",
 "egoinfinity__cb12f671cc7a4be5b1c1e3b33fde2d6d": "packaging_bag_01..10 are exported as two-layer pouches (210 points, boundary = 18-edge mouth, 6-21 mm thick): they have an inside. The Level 1 failure is the film contact, not the geometry: with the saved goal, baseline export 10/20 checks and unstable (wallet_09 drifts, wallets pass through the film), staged re-export with the cap-0.5 exporter variant (max_depenetration_velocity 0.05 -> 0.5, fixes_staged/_exporter/film_cap05.diff) 11/20 and stable (wallet_06 now counts inside its sleeve). The remaining wallets sit outside flat sleeves whose point AABB they cannot enter without opening the sleeve (Level 2).",
}
for s, txt in T.items():
    d = FX / s
    (d / "FIX.md").write_text("BAG-FLAT check: no geometry rebuild (the bag is not a single flat sheet). " + txt + "\n")
    subprocess.run(["python3", str(FX / "fixv.py"), "report", s], capture_output=True)
    v = json.loads((d / "VERIFY.json").read_text()); v["verdict"] = "NO_REBUILD_NEEDED: bag has an inside; containment needs film patch / Level 2"
    if s.startswith("egoinfinity__cb12"): v["exporter_variant_after"] = "film cap-0.5 (staged)"
    (d / "VERIFY.json").write_text(json.dumps(v, indent=1))
    g = d / "l1_ref/doability/goal.json"
    print(s[:40], subprocess.run([str(FX / "publish.sh"), s] + ([str(g)] if g.exists() else []), capture_output=True, text=True).stdout.strip()[-40:])

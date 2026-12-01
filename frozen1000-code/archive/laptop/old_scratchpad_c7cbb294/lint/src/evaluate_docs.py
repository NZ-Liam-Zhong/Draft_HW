"""Re-judge the validation facts with the current rules and print the table (dev only)."""
import json, os, sys, glob, importlib.util
L = "/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/lint/"
spec = importlib.util.spec_from_file_location("lint_scene", L + "src/lint_scene.py"); ls = importlib.util.module_from_spec(spec); spec.loader.exec_module(ls)
EXPECT = {
 "hf_c1026f6a": "soft_gap|soft_contact_small", "hf_GX011238": "soft_mesh", "hf_1c0747c4": "roll_on_soft",
 "hf_019fd66d": "floating", "hf_019fe12e": "soft_gap|soft_contact_small", "hf_019feaf4": "tip_edge",
 "hf_019ff5b7": "soft_mesh|soft_gap|soft_contact_small", "hf_019ff5ed": "soft_rest_offset", "hf_019ff614": "mech_missing",
 "hf_96d097fa": "mech_no_check", "hf_Video0892": "mech_no_check", "pk_reka46e2": "mech_missing", "pk_019feb4e": "liquid",
 "ad_GX011509": "floating|rigid_overlap|soft_gap|soft_in_rigid", "ad_EM1-1338": "-", "ad_0c35d268": "soft_contact_large|soft_gap",
 "ad_4ab7e2da": "soft_contact_large|soft_gap", "ad_019fe10c": "soft_gap|soft_contact_large",
}
DEFAULT_AD = "soft_gap|soft_contact_small|soft_contact_large"
T = dict(ls.THRESH)
for kv in sys.argv[1:]:
    k, v = kv.split("="); T[k] = float(v)
labels = dict(l.split()[:2] for l in open(L + "pass_labels.txt"))
rows = []
for f in sorted(glob.glob(L + os.environ.get("OUT", "out") + "/*.json")):
    lab = os.path.basename(f)[:-5]
    j = json.load(open(f))
    src = open(L + f"scenes/{lab}/scene.py", errors="replace").read()
    try: task = json.load(open(L + f"scenes/{lab}/task.json"))
    except Exception: task = None
    docs = "\n".join(open(L + f"scenes/{lab}/{n}", errors="replace").read() for n in ("REPORT.md", "FIDELITY.md") if os.path.exists(L + f"scenes/{lab}/{n}"))
    F = ls.judge(j["facts"], src, task, T, docs)
    fired = sorted({x["rule"] for x in F if x["severity"] in ("error", "warn")})
    phys = [r for r in fired if not r.startswith("mech_") and r not in ("liquid", "screw_loose_no_seat")]
    exp = EXPECT.get(lab, DEFAULT_AD if lab.startswith("ad_") else None)
    if lab.startswith("ok_"):
        verdict = "clean" if not fired else ("FP" if phys else "content")
    elif exp == "-":
        verdict = "n/a"
    else:
        verdict = "caught" if set(exp.split("|")) & set(fired) else "MISSED"
    rows.append((lab, verdict, exp or "", ",".join(fired), j.get("mode"), j.get("seconds"), j["facts"].get("errors")))
for r in rows: print(" | ".join(str(x) for x in r))
fails = [r for r in rows if not r[0].startswith("ok_") and r[1] != "n/a"]
oks = [r for r in rows if r[0].startswith("ok_")]
print(f"passing with physics/geometry findings (vs the Isaac gate) {sum(r[1]=='FP' for r in oks)}/{len(oks)}; with only content findings (mechanism checks) {sum(r[1]=='content' for r in oks)}")
print(f"\nfailures caught {sum(r[1]=='caught' for r in fails)}/{len(fails)}; passing with any warn/error {sum(r[1] in ('FP','content') for r in oks)}/{len(oks)}")
from collections import Counter
print("FP rules:", Counter(x for r in oks for x in r[3].split(",") if x))

if os.environ.get("MD"):
    desc = {}
    for l in open(L + "fail_set.txt"):
        p = l.split(None, 4)
        desc[p[0]] = p[4].strip() if len(p) > 4 else ""
    with open(os.environ["MD"], "w") as fh:
        fh.write("| scene (label) | real cause (from the fix) | lint verdict | rules that fired (error/warn) |\n|---|---|---|---|\n")
        for r in rows:
            fh.write(f"| {r[0]} | {desc.get(r[0], 'passing delivered scene')} | {r[1]} | {r[3] or '-'} |\n")

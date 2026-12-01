"""sweep_loosetape.py: out/ bundles whose twin builds a tape/label stuck=False AND whose scene.usda has a particle-body
bond attachment (…_bonded_<body>_attachment) on that sheet. Prints a TSV: sid, sheet, attachment prim(s), bonded vertex
count, ACCEPTED?, scene.usda md5."""
import hashlib, json, re, subprocess, sys
B = "gs://rss-frozen1000-sync/film_reexport"
def sh(*a): return subprocess.run(list(a), capture_output=True, text=True).stdout
def shb(*a): return subprocess.run(list(a), capture_output=True).stdout
outs = sorted({l.split("/")[-3] for l in sh("gsutil", "ls", f"{B}/out/*/isaac/scene.usda").split()})
rows = []
for s in outs:
    v = json.loads(sh("gsutil", "cat", f"{B}/out/{s}/VERIFY.json") or "{}")
    base = str(v.get("base", ""))
    if base.startswith("custom twin: "): tw = base[len("custom twin: "):].split()[0] + "/scene.py"
    elif base.startswith("fixed: fixes_staged"): tw = f"gs://rss-frozen1000-sync/fixes_staged/{s}/staged_twin/scene.py"
    else: tw = f"{B}/src/{s}/twin/scene.py"
    py = sh("gsutil", "cat", tw)
    if "stuck=False" not in py and "stuck = False" not in py:
        continue
    sheets = set()
    for m in re.finditer(r"tape\((.*?)\)", py, re.S):
        body = m.group(1)
        if re.search(r"stuck\s*=\s*False", body):
            n = re.search(r"name\s*=\s*['\"]([^'\"]+)['\"]", body)
            sheets.add(n.group(1) if n else "?")
    if not sheets:
        sheets = {"?"}
    usda = shb("gsutil", "cat", f"{B}/out/{s}/isaac/scene.usda")
    md5 = hashlib.md5(usda).hexdigest()[:8]; txt = usda.decode("utf-8", "replace")
    hits = []
    for sheet in sheets:
        pat = re.escape(sheet) if sheet != "?" else r"\w+"
        for m in re.finditer(r'def \w+ "(' + pat + r'_bonded_[^"]+_attachment)"', txt):
            seg = txt[m.end(): m.end() + 4000]
            k = re.search(r"int\[\] omniphysics:vtxIndicesSrc0 = \[([^\]]*)\]", seg) or re.search(r"vtxIndices\w* = \[([^\]]*)\]", seg)
            nv = len([x for x in (k.group(1).split(",") if k else []) if x.strip()])
            hits.append((sheet if sheet != "?" else m.group(1).split("_bonded_")[0], m.group(1), nv))
    acc = bool(sh("gsutil", "ls", f"{B}/out/{s}/ACCEPTED").strip())
    for sheet, prim, nv in hits:
        rows.append((s, sheet, prim, nv, "ACCEPTED" if acc else "not-accepted", md5))
    if not hits:
        print(f"# {s}: stuck=False sheets {sorted(sheets)} -- no bond attachment in the bundle", file=sys.stderr)
print("sid\tsheet\tattachment_prim\tbonded_vtx\tstate\tscene_usda_md5")
for r in rows: print("\t".join(map(str, r)))

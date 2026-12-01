import sys, json, math, subprocess
C = {"seal": 1200, "snap": 120, "plug": 120, "button": 120, "switch": 120, "screw": 150, "stick": 120, "join": 120}
OVH, CAP = 150, 3600; B = "gs://rss-frozen1000-sync"
out = open(sys.argv[2], "w")
for i, ln in enumerate(open(sys.argv[1])):
    f = ln.rstrip("\n").split("\t")
    if i == 0 or f[2] == "-" or not f[3] or int(f[3]) == 0: continue
    sid, rel, kind, ts = f[0], f[1], f[2], f[4].split(",")
    work = sum(C.get(t, 0) for t in ts)
    if work == 0: continue
    n = math.ceil(work / (CAP - OVH))
    if n == 1: out.write(f"{sid}@{rel}\n"); continue
    url = f"{B}/film_reexport/out/{sid}/isaac" if kind == "kit_release" else f"{B}/to_gcp/doability/{sid}/isaac"
    man = json.loads(subprocess.run(["gsutil", "cat", url + "/manifest.json"], capture_output=True, text=True).stdout)
    chunks, cur, cw = [], [], 0
    for d in man["mechanisms"]:
        c = C.get(d.get("type"), 0)
        if cur and cw + c > CAP - OVH: chunks.append(cur); cur, cw = [], 0
        cur.append(d["name"]); cw += c
    chunks.append(cur)
    for ch in chunks: out.write(f"{sid}:{','.join(ch)}@{rel}\n")

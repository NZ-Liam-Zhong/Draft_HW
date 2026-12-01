import json, subprocess, sys, re
B = "gs://rss-frozen1000-sync/from_gcp/doability_level1"
def cat(u):
    r = subprocess.run(["gcloud", "storage", "cat", u], capture_output=True, text=True); return r.stdout if r.returncode == 0 else ""
out = []
for sid in [l.strip() for l in open("recent_mine.txt") if l.strip()]:
    try: res = json.loads(cat(f"{B}/{sid}/result.json"))
    except Exception: continue
    runs = subprocess.run(["gcloud", "storage", "ls", f"{B}/{sid}/doability/**/level1_result.json"], capture_output=True, text=True).stdout.split()
    um = []; nrun = 0
    for u in runs:
        try: j = json.loads(cat(u))
        except Exception: continue
        nrun += 1
        for c in j.get("checks", []):
            ch = c.get("check", {})
            if ch.get("measure") == "containment" and (c.get("value") is None or "unmeasur" in json.dumps(c.get("detail", "")).lower()):
                um.append(f'{u.split("/doability/")[1].split("/level1_result")[0]}:containment({ch.get("args",{}).get("a") or ch.get("args",{}).get("obj")},{ch.get("args",{}).get("region") or ch.get("args",{}).get("b")})')
        for x in j.get("unmeasurable") or []:
            s = json.dumps(x)
            if "containment" in s: um.append(u.split("/doability/")[1].split("/level1_result")[0] + ":" + s[:120])
    md = cat(f"{B}/{sid}/doability/DOABILITY_L1.md")
    mdu = bool(re.search(r"unmeasur", md, re.I))
    out.append({"scene": sid, "started": res.get("started"), "finished": res.get("finished"), "verdict": res.get("verdict_line", "")[:80],
                "runs": nrun, "unmeas_containment": sorted(set(um))[:6], "md_mentions_unmeasurable": mdu})
    print(json.dumps(out[-1]), flush=True)

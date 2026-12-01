"""Rewrite the results CSV with post-triage truth: corrected_verdict from corrected.json (verdict_label / new_verdict),
and held refreshed from the VM's result.json for rows still held (a triage agent may have cleared the hold)."""
import csv, json, subprocess
from pathlib import Path
D = Path(__file__).resolve().parent
B = "gs://rss-frozen1000-sync/from_gcp/doability_level1"
COLS = ["scene", "vm", "verdict", "held", "blocked_calls", "doability_l1_first_line", "cost_usd", "finished",
        "toolkit_suspect", "toolkit_snippet", "corrected_verdict", "held_note"]


def refresh(out, ssh, cols=None):
    cols = cols or COLS
    cache_p = D / "corrected_cache.json"
    cache = json.loads(cache_p.read_text()) if cache_p.exists() else {}
    r = subprocess.run(["timeout", "90", "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", "rss-fix-l4d.asia-southeast1-c.domino-514406", f"gcloud storage ls -l '{B}/*/corrected.json'"], capture_output=True, text=True)  # via l4d
    for l in r.stdout.splitlines():
        p = l.split()
        if len(p) < 3 or not p[-1].endswith("corrected.json"): continue
        sid, stamp = p[-1].split("/")[-2], p[1]
        if cache.get(sid, {}).get("stamp") == stamp: continue
        c = subprocess.run(["timeout", "90", "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", "rss-fix-l4d.asia-southeast1-c.domino-514406", f"gcloud storage cat {p[-1]}"], capture_output=True, text=True)
        try:
            j = json.loads(c.stdout)
            lab = j.get("verdict_label") or ("new_verdict=%s" % j.get("new_verdict"))
        except Exception:
            continue
        cache[sid] = {"stamp": stamp, "label": lab}
    cache_p.write_text(json.dumps(cache))
    rows = [dict(zip(cols, row)) for row in list(csv.reader(open(out)))[1:]]
    for x in rows:
        for c in cols: x.setdefault(c, "")
        if x["scene"] in cache: x["corrected_verdict"] = cache[x["scene"]]["label"]
        if x["held"] == "True":
            rc, o = ssh(x["vm"], "python3 -c \"import json,os;f=[p for p in ('/home/test/rss/doab_level1/%s/result.json','/home/test/rss/l1eval/work/%s/result.json') if os.path.exists(p)][0];r=json.load(open(f));"
                        "print('HELDJSON'+json.dumps({'held':r.get('held'),'c':(r.get('held_cleared') or {}).get('reason','')}))\"" % (x["scene"], x["scene"]))
            for l in o.splitlines():
                if l.startswith("HELDJSON"):
                    h = json.loads(l[8:])
                    if h["held"] is False:
                        x["held"] = "False"; x["held_note"] = "hold cleared by triage: " + h["c"][:200]
    tmp = out.with_suffix(".tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.writer(f); w.writerow(cols)
        for x in rows: w.writerow([x[c] for c in cols])
    tmp.replace(out)

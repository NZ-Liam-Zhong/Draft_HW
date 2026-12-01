"""jb_scan.py: finished Level 1 twins whose level1 logs show the joint-break listener traceback (a hidden break),
with the verdict (DOABILITY_L1.md first line) and the result's pass/joint_breaks."""
import glob, json, os
W = os.path.expanduser("~/rss/robosimstudio/examples/live/twins")
for T in sorted(glob.glob(W + "/*__level1")):
    logs = glob.glob(T + "/doability/level1*.log") + glob.glob(T + "/doability/*/level1*.log")
    n = 0
    for f in logs:
        try:
            n += open(f, errors="replace").read().count("breaks.append(dict(ev.payload))")
        except Exception:
            pass
    if not n:
        continue
    md = T + "/doability/DOABILITY_L1.md"
    verdict = open(md).readline().strip() if os.path.exists(md) else "?"
    res = T + "/doability/level1/level1_result.json"
    try:
        r = json.load(open(res)); p = r.get("pass")
    except Exception:
        p = None
    print(os.path.basename(T)[:-8], "|", verdict, "| pass", p, "| tracebacks", n, "| goal", os.path.exists(T + "/doability/goal.json"))

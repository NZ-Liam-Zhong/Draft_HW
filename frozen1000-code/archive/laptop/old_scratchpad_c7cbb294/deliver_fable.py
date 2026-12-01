"""Deliver the Fable 5.2 builds of the content-blocked clips from E to the NAS (user OK 2026-11-10).

Uses pull_results.pull() (same copy: twin without the clip, results, logs, status.json last), but to the scene's
own NAS folder Finished_Scenes/rss/<scene_id>/ (pull_results puts non-codex agents under <scene_id>/_<agent>/).
Delivered only if: status.json present, Isaac check ok, task.json present, grain check not failing, and nothing is
on the NAS at that path yet. Results of the second runner live under ~/rss_b (its logs too).
"""
import json, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, "/home/test/rss_real2sim_pipeline/runner")
import pull_results as pr

HOST = "rss-e-u"
NAS = Path("/mnt/nas/Finished_Scenes/rss")
SCRATCH = Path("/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/deliver_tmp")
SCRATCH.mkdir(exist_ok=True)
ids = [l.split(",")[0] for l in subprocess.run(["ssh", "-o", "BatchMode=yes", HOST, "tail -n +2 ~/rss/runner/queue_fable_blocked.csv"],
                                              capture_output=True, text=True).stdout.split() if l.strip()]
probe = r'''
import json,os,sys
out={}
for sid in sys.argv[1:]:
    for root in ("rss","rss_b"):
        R=os.path.expanduser(f"~/{root}/results/{sid}__claude")
        if not os.path.exists(R+"/status.json"): continue
        J=lambda p: json.load(open(p)) if os.path.exists(p) else None
        st=J(R+"/status.json") or {}; ic=J(R+"/isaac/isaac_check.json") or {}; gc=J(R+"/isaac/grain_check.json")
        tw=os.path.expanduser(f"~/rss/robosimstudio/examples/live/twins/{sid}__claude")
        out[sid]=dict(root=root, isaac=ic.get("ok"), tol=ic.get("tolerance"), task=os.path.exists(tw+"/task.json"),
                      grain=None if not gc or not gc.get("grains") else gc.get("ok"), cat=st.get("failure_category"),
                      cost=(st.get("claude_usage") or {}).get("cost_usd"), secs=st.get("total_seconds"),
                      mtime=int(os.stat(R+"/status.json").st_mtime))
print(json.dumps(out))
'''
info = json.loads(subprocess.run(["ssh", "-o", "BatchMode=yes", HOST, "python3", "-", *ids], input=probe,
                                 capture_output=True, text=True).stdout)
report = []
for sid in ids:
    i = info.get(sid)
    if not i:
        report.append((sid, "not finished")); continue
    ok = i["isaac"] is True and i["task"] and i["grain"] is not False and i["cat"] not in ("content_blocked",)
    dest = NAS / sid
    if not ok:
        report.append((sid, f"NOT delivered: {i}")); continue
    if dest.exists():
        report.append((sid, "already on the NAS, left as is")); continue
    pr.REMOTE = i["root"]
    pr.TWINS = "rss/robosimstudio/examples/live/twins"
    r = pr.pull(HOST, f"{sid}__claude", dest, SCRATCH)
    if r.get("status") == "ok":
        (dest / "status.host_mtime").write_text(str(i["mtime"]))
        (dest / "status.host").write_text(HOST)
    report.append((sid, f"{r.get('status')} {r.get('mb', '')} MB {r.get('error', '')}"))
    print(time.strftime("%H:%M:%S"), sid, report[-1][1], flush=True)
json.dump(info, open(SCRATCH.parent / "fable_blocked_info.json", "w"), indent=1)
for s, m in report:
    print(s, "|", m)

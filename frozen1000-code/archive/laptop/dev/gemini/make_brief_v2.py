"""Retrofit v2 briefs (2026-11-05): the v1 brief + the previous attempt's diff and its Isaac failure, and the agent
runs the Isaac check itself (isaac_try.sh) until it passes. Usage: make_brief_v2.py <ids.txt> <out.csv>"""
import csv, glob, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_brief import brief, RULES_V2, NAS
from examples import example_for

rows = {}
for f in sorted(glob.glob(str(Path(__file__).resolve().parent / "*.csv")), key=lambda p: Path(p).stat().st_mtime):
    try:
        for r in csv.DictReader(open(f)):
            if r.get("scene_id") and r.get("mechanisms_hint") and "Isaac adjustment" not in r["mechanisms_hint"]:
                rows[r["scene_id"]] = {k: r.get(k, "") for k in ("scene_id", "instruction", "mechanisms_hint", "expect")}
                rows[r["scene_id"]]["mechanisms_hint"] = r["mechanisms_hint"].split("\n\nBRIEF")[0]
    except Exception:
        pass

def failure(d):
    try: c = json.load(open(d / "retrofit_failed/result/isaac/isaac_check.json"))
    except Exception: return "  (no Isaac report from the previous attempt)"
    out = [f"  Isaac: {'PASS' if c.get('ok') else 'FAIL'} ({c.get('tolerance')}), finite {c.get('finite')}"]
    for m in c.get("mechanisms") or []:
        bad = [e for e in m.get("errors") or []]
        if bad or m.get("ok") is False:
            out.append(f"  mechanism {m.get('name')} ({m.get('type')}): ok={m.get('ok')} held_at_rest={m.get('held_at_rest')} "
                       f"rest motion {1000*(m.get('rest_relative_motion_m') or 0):.1f} mm; " + "; ".join(bad)[:300])
    for e in (c.get("joint_break_events") or [])[:5]: out.append(f"  joint break: {str(e)[:200]}")
    for r in (c.get("rest_failures") or [])[:6]: out.append(f"  {r['body'].split('/')[-1]} drifted {r['drift_m']*1000:.1f} mm at rest")
    for w in (c.get("worst_pose") or [])[:3]: out.append(f"  start pose error {w['body'].split('/')[-1]}: {w['err_m']*1000:.1f} mm")
    return "\n".join(out)

TRY = """THIS IS A SECOND ATTEMPT. A previous session already tried this retrofit; its change built and passed the
RSS checks but FAILED the Isaac check below. Start from the delivered scene (what you have now), use the previous
change as a head start where it was right, and fix what made Isaac fail.

You can run the Isaac check yourself (from this twin folder):
  /opt/rss/r2adj/isaac_try.sh start    # export THIS folder to Isaac + rest check, in the background (5-10 min)
  /opt/rss/r2adj/isaac_try.sh result   # PASS/FAIL and which bodies or mechanisms moved and by how much
Workflow: write your mechanism change, ./ctl check it, then `isaac_try.sh start`; keep working while it runs; read
`result`; fix and repeat until it PASSES (expect 2-4 rounds). Typical Isaac failures and fixes:
- mechanism not held at rest / joint slips: break_force too low for the held mass (keep >= 5x weight), or the two
  parts start apart/interpenetrating at the joint so the joint pulls them together: build them exactly at the mated pose.
- a body drifts a few mm-cm: it starts slightly inside or above another body; move it by that amount.
- large motion / non-finite: overlapping starts or a mechanism joining bodies far apart.
Only the final scene.py counts; the delivery gates re-run the same export. If after 3 rounds it still fails, keep
only the mechanisms that pass, remove the failing one, and say why in REPORT."""

def v2(sid):
    r = rows[sid]; d = NAS / sid
    diff = (d / "retrofit_failed/result/retrofit.diff")
    dl = diff.read_text(errors="replace").splitlines() if diff.exists() else []
    hint = r["mechanisms_hint"] + "\n\n" + brief(sid, r["mechanisms_hint"])
    ex = example_for(r["expect"]) if r.get("expect") else None
    if ex: hint += "\n\n" + ex
    hint += "\n\n" + TRY + "\n\nPREVIOUS ATTEMPT'S ISAAC RESULT:\n" + failure(d)
    hint += "\n\nPREVIOUS ATTEMPT'S CHANGE (diff" + (f", first 120 of {len(dl)} lines" if len(dl) > 120 else "") + "):\n" + "\n".join(dl[:120])
    hint += "\n\n" + RULES_V2.replace("you have 30 minutes in all", "you have 60 minutes in all").replace(
        "Leave 5 minutes for the REPORT.", "Leave 5 minutes for the REPORT. Isaac rounds take 5-10 min each: start the first early.")
    return {**r, "mechanisms_hint": hint}

ids = [l.split()[0] for l in open(sys.argv[1]) if l.strip()]
for s in ids:  # not in a local CSV (a D lane): take the hint the previous attempt was given
    if s in rows: continue
    try:
        j = json.load(open(NAS / s / "retrofit_failed/result/status.json")); h = (j.get("retrofit") or {}).get("mechanisms_hint") or ""
        task = json.load(open(NAS / s / "twin/task.json"))
        if h: rows[s] = {"scene_id": s, "instruction": task.get("instruction", ""), "mechanisms_hint": h.split("\n\nBRIEF")[0], "expect": ""}
    except Exception: pass
missing = [s for s in ids if s not in rows]
out = [v2(s) for s in ids if s in rows]
w = csv.DictWriter(open(sys.argv[2], "w", newline=""), fieldnames=["scene_id", "instruction", "mechanisms_hint", "expect"])
w.writeheader(); w.writerows(out)
print(len(out), "briefs; missing source rows:", missing)

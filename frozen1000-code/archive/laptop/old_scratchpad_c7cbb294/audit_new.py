"""Audit each newly delivered scene on the NAS once (2026-11-05). Flags what today's reviews found by hand:
Isaac not passing, soft objects on the old (pre-fix) export, mechanisms without task checks, loose screws without
a seat pose (can never seat), loose screws WITH a seat (need the seat check), soft kinds left on MuJoCo next to joins.
Writes one line per scene to audit_new.log; problems also to audit_flags.txt."""
import json, os, re, sys, time
NAS = "/mnt/nas/Finished_Scenes/rss/"
S = "/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/"
SEEN = S + "audit_seen.txt"; LOG = S + "audit_new.log"; FLAGS = S + "audit_flags.txt"
K = "snap|join|screw|seal|stick|plug|button|switch"
since = float(sys.argv[1]) if len(sys.argv) > 1 else time.time() - 86400
seen = set(open(SEEN).read().split()) if os.path.exists(SEEN) else set()

def audit(s):
    d = NAS + s; flags = []
    try:
        src = open(d + "/twin/scene.py", errors="replace").read(); task = json.load(open(d + "/twin/task.json"))
    except Exception as e:
        return [f"unreadable twin ({e})"]
    try:
        ic = json.load(open(d + "/isaac/isaac_check.json"))
        if not ic.get("ok"): flags.append(f"Isaac check not passing ({ic.get('tolerance')})")
    except Exception:
        flags.append("no Isaac check report")
    try:
        m = json.load(open(d + "/isaac/manifest.json")); c = m.get("counts") or {}
        soft = bool(m.get("cloth")) or any(k.startswith("deformables") for k in c)
        if soft and (m.get("options") or {}).get("deformable_rigid_material_api") is not False:
            flags.append("soft objects on the OLD export (no cloth fix)")
    except Exception:
        pass
    checks = [(c.get("args") or {}).get("a") for c in (task.get("success") or {}).get("checks") or []
              if c.get("measure") == "mechanism_state"]
    for mm in re.finditer(r"rss\.(" + K + r")\(\s*(?:name\s*=\s*)?f?['\"]([^'\"]+)['\"]", src):
        kind, name = mm.groups(); call = src[mm.start(): mm.start() + 500]
        depth, i = 0, mm.start() + len("rss." + kind)
        while i < len(src):
            ch = src[i]; depth += (ch == "(") - (ch == ")"); i += 1
            if depth == 0: break
        call = src[mm.start(): i]
        has_check = name in checks or ("{" in name and checks) or (name.endswith("_") and any(str(x).startswith(name) for x in checks))
        if kind == "screw" and re.search(r"state\s*=\s*['\"]loose['\"]", call):
            if not re.search(r"\bmated\s*=", call):
                want = None
                for c in (task.get("success") or {}).get("checks") or []:
                    if (c.get("args") or {}).get("a") == name: want = c.get("value")
                if want in ("seated", "threaded"): flags.append(f"screw {name} starts loose WITHOUT a seat and must end {want}: can never seat")
            else:
                flags.append(f"screw {name} has a seat pose: seat check needed")
        if not has_check:
            flags.append(f"{kind} {name} has no task check (fine only if the task does not operate it)")
    if re.search(r"rss\.(" + K + r")\(", src) and re.search(r"rss\.(rod|paper|sheet)\(|ClothSpec", src):
        if "MUJOCO_500HZ" in src and not re.search(r"with_backend\(\s*['\"](rod|paper|cloth)['\"]|\(\s*['\"](rod|paper|cloth|sheet)['\"]\s*,\s*rss\.backend\(", src):
            # (both forms route the soft kinds: with_backend('rod', ...) and a backends=(('rod', rss.backend(...)),) tuple)
            flags.append("joins next to cables/paper/cloth without routing the soft kinds to vbd")
    return flags

new = []
for s in sorted(os.listdir(NAS)):
    if s.startswith("_") or s in seen: continue
    st = NAS + s + "/status.json"
    if not os.path.exists(st) or os.path.getmtime(st) < since: continue
    if os.path.exists(NAS + s + "/RETROFIT.md"): continue   # retrofits were reviewed by hand
    new.append(s)
import subprocess
def host_of(s):
    """Which build host has this scene's result (D, or the C creation pilot since 2026-11-06)."""
    for h in ("rss-d", "rss-c"):
        if subprocess.run(["ssh", "-n", "-o", "BatchMode=yes", h, f"test -d /home/rss/rss/results/{s}__codex"],
                          capture_output=True).returncode == 0:
            return h
    return "rss-d"


def quarantine(s, known_blocked=False):
    """An incomplete delivery (no task.json, or content-filter blocked): out of the main folder; its result cleared
    on the host that built it so that host rebuilds it -- unless Azure's content filter blocks it (then parked)."""
    os.makedirs(NAS + "_incomplete", exist_ok=True); os.rename(NAS + s, NAS + "_incomplete/" + s)
    h = host_of(s)
    # A clip whose images Azure's content filter blocks would only fail again (2026-11-06): park it instead
    # (job.json.blocked plus a results/<id>__blocked marker, so neither the feeder nor the runner takes it again).
    blocked = known_blocked or subprocess.run(["ssh", "-n", "-o", "BatchMode=yes", h,
                              f"grep -l 'content policy violation' /home/rss/rss/runner/logs/{s}__codex/agent.jsonl"],
                             capture_output=True, text=True).stdout.strip()
    if blocked:
        subprocess.run(["ssh", "-n", "-o", "BatchMode=yes", h,
                        f"mkdir -p /home/rss/rss/results_incomplete /home/rss/rss/results/{s}__blocked && "
                        f"mv /home/rss/rss/results/{s}__codex /home/rss/rss/results_incomplete/ 2>/dev/null; "
                        f"echo 'Azure content filter blocks this clip images' > /home/rss/rss/results/{s}__blocked/BLOCKED.txt; echo {s} >> /home/rss/tmp/blocked_clips.txt; "
                        f"cd /home/rss/rss/sources/{s} 2>/dev/null && for f in job.json job.json.hold; do [ -e $f ] && mv $f job.json.blocked; done"],
                       capture_output=True)
        return "blocked"
    subprocess.run(["ssh", "-n", "-o", "BatchMode=yes", h,
                    f"mkdir -p /home/rss/rss/results_incomplete && mv /home/rss/rss/results/{s}__codex /home/rss/rss/results_incomplete/ 2>/dev/null"],
                   capture_output=True)
    return "requeued"
with open(LOG, "a") as lg, open(FLAGS, "a") as fl, open(SEEN, "a") as sn:
    for s in new:
        try:
            cblk = bool(json.load(open(NAS + s + "/status.json")).get("content_blocked"))
        except Exception:
            cblk = False
        if cblk or (not os.path.exists(NAS + s + "/twin/task.json") and os.path.exists(NAS + s + "/twin/scene.py")):
            how = quarantine(s, known_blocked=cblk); t = time.strftime("%H:%M:%S")
            what = "requeued on D" if how == "requeued" else "NOT requeued: Azure's content filter blocks its images (parked on D)"
            lg.write(f"{t} {s}: INCOMPLETE (no task.json): moved to _incomplete, {what}\n")
            fl.write(f"{t} {s}: INCOMPLETE (no task.json): moved to _incomplete, {what}\n"); sn.write(s + "\n"); continue
        f = audit(s); t = time.strftime("%H:%M:%S")
        lg.write(f"{t} {s}: {'OK' if not f else '; '.join(f)}\n")
        if any(not x.endswith("(fine only if the task does not operate it)") for x in f):
            fl.write(f"{t} {s}: {'; '.join(f)}\n")
        sn.write(s + "\n")
print(len(new), "scenes audited")

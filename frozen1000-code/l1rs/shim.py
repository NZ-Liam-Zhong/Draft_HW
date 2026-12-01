"""L1 RE-SCORE SERVICE, laptop shim (I/O only; all compute and decisions are in l1rs/svc.py on rss-fix-l4d).
Only the laptop sees the NAS and the Desktop sheets, so this part must run here:
  1. every POLL s: stat RELEASE_LOG.tsv; if it grew, ONE tail read from the saved byte offset.
  2. new version-changing rows -> stage the released folder: tar from the NAS over ssh into l4d, which records kind and
     scene md5 and mirrors it to to_gcp/doability/SID (rsync, process_count=1); at most 3 at once, nice 19.
     Then append the entry to l4d:~/rss/l1rs/inbox.tsv.
  3. pull new outbox lines from l4d: results -> ~/Desktop/doability_l1_rerun_20261113_results.csv, then the bucket mirror,
     STATUS (status_rows.py) and fix queue (queue_rule.py) via feeder3's own functions. Counts flips.
STOP file: l1rs/STOP_SHIM."""
import csv, json, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

D = Path(__file__).resolve().parent
SP = D.parent
sys.path.insert(0, str(SP / "l1f"))
import feeder3 as F  # write_row/COLS/refresh_mirror/update_sheets (main() is guarded)
F.LOG = D / "shim.log"  # feeder3's helpers log here

NAS = "/mnt/nas/Finished_Scenes/Usable_Scenes_1278"
RL = NAS + "/RELEASE_LOG.tsv"
VMH = "rss-fix-l4d.asia-southeast1-c.domino-514406"
DESK = Path.home() / "Desktop"
POLL = 720
NOCHG = ("RULE_NOTE", "NOTE_DROP", "VERIFIED_NOOP", "SUPERSEDE")
EXCL = ["--exclude=*.pre_*", "--exclude=_*", "--exclude=.DS_Store"]
ST = D / "shim_state.json"
_lk = threading.Lock()


def log(*a):
    with _lk, open(D / "shim.log", "a") as f:
        f.write(time.strftime("%Y-%m-%dT%H:%M:%S%z ") + " ".join(map(str, a)) + "\n")


def ssh(cmd, t=120, inp=None):
    try:
        r = subprocess.run(["timeout", str(t), "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", VMH, cmd],
                           input=inp, capture_output=True, text=True, timeout=t + 10)
        return r.returncode, r.stdout
    except Exception as e:
        return 1, str(e)


def load():
    return json.loads(ST.read_text())


def save(s):
    ST.with_suffix(".tmp").write_text(json.dumps(s)); ST.with_suffix(".tmp").replace(ST)


def status_verdicts(fids):
    return {r["id"]: r["l1_verdict"] for r in csv.DictReader(open(DESK / "frozen1000_L1_STATUS.csv")) if r["id"] in fids}


_RIDX = {"t": 0, "m": {}}


def _rel_md5(sid):
    """released isaac/scene.usda md5 from the coordinator's release index (refreshed every 10 min)."""
    if time.time() - _RIDX["t"] > 600:
        r = subprocess.run(["timeout", "120", "gcloud", "storage", "cat", "gs://rss-frozen1000-sync/scratch/coordinator/release_scene_md5.tsv"],
                           capture_output=True, text=True)
        if r.returncode == 0:
            m = {}
            for l in r.stdout.splitlines():
                q = l.split("\t")
                if len(q) >= 2 and len(q[1]) == 32: m[q[0]] = q[1]
            _RIDX["m"] = m; _RIDX["t"] = time.time()
    return _RIDX["m"].get(sid)


def _gcs_md5(url):
    import base64, re
    r = subprocess.run(["timeout", "60", "gcloud", "storage", "ls", "-L", url], capture_output=True, text=True)
    m = re.search(r"Hash \(MD5\):\s*(\S+)", r.stdout)
    return base64.b64decode(m.group(1)).hex() if m else None


def _nas_md5(path):
    r = subprocess.run(["timeout", "60", "md5sum", path], capture_output=True, text=True)
    return r.stdout.split()[0] if r.returncode == 0 and r.stdout else None


def stage_skip(sid):
    """2026-11-17 (coordinator, full re-score speed-up): skip the NAS->bucket upload when the bucket copy is already the
    released scene: rss scenes only; isaac/scene.usda md5 == release index md5, AND twin/task.json + level1/doability/goal.json
    (when present on the NAS) equal on both sides. Any doubt -> None (normal staging)."""
    base = f"{NAS}/{sid}"
    if Path(f"{base}/task_definition.json").exists() or not Path(f"{base}/isaac").exists(): return None
    rel = _rel_md5(sid); B = f"gs://rss-frozen1000-sync/to_gcp/doability/{sid}"
    if not rel or _gcs_md5(f"{B}/isaac/scene.usda") != rel: return None
    for f in ("twin/task.json", "level1/doability/goal.json"):
        if Path(f"{base}/{f}").exists():
            n = _nas_md5(f"{base}/{f}")
            if not n or _gcs_md5(f"{B}/{f}") != n: return None
    log("stage skip (bucket copy already the released scene)", sid, rel[:8])
    return "rss", rel


def stage(sid):
    sk = stage_skip(sid)
    if sk: return sk
    remote = (f"set -e; D=~/l1rs_stage; mkdir -p $D; rm -rf $D/{sid}; tar -xf - -C $D; "
              f"if [ -f $D/{sid}/task_definition.json ]; then K=eval; M=$(md5sum < $D/{sid}/scene.usda | cut -c1-32); "
              f"else K=rss; M=$( [ -f $D/{sid}/isaac/scene.usda ] && md5sum < $D/{sid}/isaac/scene.usda | cut -c1-32 || echo none); fi; "
              f"export CLOUDSDK_STORAGE_PROCESS_COUNT=1 CLOUDSDK_STORAGE_THREAD_COUNT=4; "
              f"gcloud storage rsync -r --delete-unmatched-destination-objects $D/{sid} gs://rss-frozen1000-sync/to_gcp/doability/{sid} >/dev/null 2>&1; "
              f"rm -rf $D/{sid}; echo STAGED_OK $K $M")
    for attempt in (1, 2):
        t0 = time.time()
        tar = subprocess.Popen(["nice", "-n", "19", "tar", "-C", NAS, "-cf", "-", *EXCL, sid], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        r = subprocess.run(["nice", "-n", "19", "timeout", "3600", "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", "-o", "Compression=no",
                            VMH, remote], stdin=tar.stdout, capture_output=True, text=True)
        tar.stdout.close(); terr = tar.stderr.read().decode(errors="replace"); tar.wait()
        ok = [l.split() for l in r.stdout.splitlines() if l.startswith("STAGED_OK")]
        if r.returncode == 0 and ok and tar.returncode == 0:
            log("staged", sid, ok[0][1], ok[0][2][:8], f"{time.time() - t0:.0f}s")
            return ok[0][1], ok[0][2]
        log("PROBLEM stage fail", sid, f"attempt {attempt}", tar.returncode, r.returncode, (terr + r.stderr)[-200:].replace("\n", " "))
        time.sleep(30)
    return None


def new_rows(s):
    """[(sid, fix_type, rel_time)] from release-log rows appended since the saved offset (one tail read)."""
    try:
        size = int(subprocess.run(["timeout", "60", "stat", "-c", "%s", RL], capture_output=True, text=True).stdout.strip())
    except Exception:
        log("PROBLEM release log stat failed"); return []
    if size <= s["off"]:
        if size < s["off"]: log("PROBLEM release log shrank", size, s["off"])
        return []
    r = subprocess.run(["timeout", "120", "tail", "-c", f"+{s['off'] + 1}", RL], capture_output=True)
    data = r.stdout
    end = data.rfind(b"\n")
    if r.returncode or end < 0: return []
    s["off"] += end + 1
    out = []
    for l in data[:end].decode(errors="replace").split("\n"):
        s["lines"] += 1
        f = l.split("\t")
        if len(f) < 3: continue
        if f[1].startswith("(") or f[2].startswith(NOCHG): log("release row (no scene change, not re-run)", f[1], f[2]); continue
        out.append((f[1], f[2], f[0]))
    return out


def handle_new(s, rows):
    if not rows: return
    paths = {r["scene_id"]: r["frozen_id"] for r in csv.DictReader(open(DESK / "frozen1000_paths.csv"))}
    want = {}
    for sid, ft, t in rows: want[sid] = (ft, t)  # last row per scene wins
    todo = []
    for sid, (ft, t) in want.items():
        fid = paths.get(sid)
        if not fid:
            log("PROBLEM release row for a scene not in frozen1000_paths.csv (not re-run)", sid, ft); continue
        if subprocess.run(["timeout", "60", "test", "-d", f"{NAS}/{sid}"]).returncode:
            log("released folder missing (moved out?), not re-run", sid, ft); continue
        todo.append((sid, fid, ft, t))
    old = status_verdicts({x[1] for x in todo})
    def one(x):
        sid, fid, ft, t = x
        r = stage(sid)
        if not r: return
        with _lk:
            s["seq"] += 1; seq = s["seq"]
        reason = ("release " if not ft.startswith("BACKLOG") else "") + f"{ft} {t}"
        line = "\t".join(map(str, [seq, sid, fid, t, ft, r[0], r[1], old.get(fid, ""), reason.replace("\t", " ")])) + "\n"
        rc, out = ssh("mkdir -p ~/rss/l1rs && flock ~/rss/l1rs/.inbox.lock tee -a ~/rss/l1rs/inbox.tsv >/dev/null && echo OK", 60, inp=line)
        log("inbox", seq, sid, ft) if "OK" in out else log("PROBLEM inbox append failed", sid, out[-200:])
    with ThreadPoolExecutor(3) as ex:  # at most 3 uploads at once
        list(ex.map(one, todo))


def pull(s):
    rc, out = ssh(f"tail -n +{s['out_n'] + 1} ~/rss/l1rs/outbox.jsonl 2>/dev/null; echo __END", 60)
    if "__END" not in out:
        log("PROBLEM outbox read failed"); return
    msgs = []
    for l in out.splitlines():
        try:
            m = json.loads(l)
        except Exception:
            continue
        if m.get("n") == s["out_n"] + 1 + len(msgs): msgs.append(m)
    if not msgs: return
    landed, fids = [], []
    for m in msgs:
        if m["t"] == "result":
            F.write_row(m["row"]); landed.append(m["sid"]); fids.append(m["fid"])
            s["c"]["rescored" if m["row"][2] != "INFRA FAIL" else "infra"] += 1
            if m["row"][2] == "INFRA FAIL": log("PROBLEM infra fail twice", m["sid"], m["row"][5][:150])
        elif m["t"] == "carried":
            fids.append(m["fid"]); s["c"]["carried"] += 1; log("carried (release has fresh L1)", m["sid"], m.get("pass_"))
        elif m["t"] == "deploy":
            log(f"DEPLOY {m['cls']}", m["file"], m["owner"], m["dutc"])
            s["deploys"].append(m)
    s["out_n"] = msgs[-1]["n"]; save(s)
    if fids:
        before = status_verdicts(set(fids))
        try:
            if landed: F.refresh_mirror(landed)
            F.update_sheets(fids)
        except Exception as e:
            log("PROBLEM sheet update error", repr(e))
        after = status_verdicts(set(fids))
        for i in set(fids):
            b, a = before.get(i, ""), after.get(i, "")
            if a != b and a in ("VALID", "NOT_VALID"):
                s["c"]["to_" + a.lower()] += 1
                with open(D / "flips.tsv", "a") as f: f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\t{i}\t{b}\t{a}\n")
                log("flip", i, b, "->", a)
    for m in msgs:
        if m["t"] == "result": log("result", m["sid"], m["row"][2])
    save(s)


def main():
    s = load(); log("shim start")
    bl = D / "backlog.tsv"
    if bl.exists() and not s.get("backlog_done"):
        rows = [l.rstrip("\n").split("\t") for l in open(bl) if l.strip()]
        handle_new(s, [(r[0], "BACKLOG " + r[1], r[2]) for r in rows] + new_rows(s)); s["backlog_done"] = True; save(s)
    while True:
        if (D / "STOP_SHIM").exists():
            log("STOP_SHIM"); return
        try:
            handle_new(s, new_rows(s)); save(s)
            pull(s)
            hb = time.strftime("%Y-%m-%dT%H:%M:%S%z") + " " + json.dumps(s["c"]) + f" lines={s['lines']}\n"
            (D / "heartbeat").write_text(hb)
        except Exception as e:
            import traceback; log("PROBLEM loop error", repr(e), traceback.format_exc()[-500:].replace("\n", " | "))
        time.sleep(POLL)


if __name__ == "__main__":
    main()

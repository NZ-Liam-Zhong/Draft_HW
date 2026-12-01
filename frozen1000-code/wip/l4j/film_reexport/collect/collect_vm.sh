#!/bin/bash
# collect_vm.sh (l4j port of the laptop collect.sh): status.json -> CSVs in collect/, uploaded to gs://rss-frozen1000-sync/film_reexport/status_csv/
D=/home/test/rss/film_reexport/collect/status; mkdir -p $D
nice -n 19 python3 /home/test/rss/film_reexport/collect/stale_fix_check.py > /home/test/rss/film_reexport/collect/stale_fix.out 2>&1
nice -n 19 python3 - <<'P'
import csv, json, subprocess, os
import fcntl, tempfile
def locked_write(path, write_fn):
    """Shared-file rule: flock ~/Desktop/.<csvname>.lock, write a temp file next to it, mv it into place."""
    d, n = os.path.dirname(path), os.path.basename(path)
    with open(os.path.join(d, f".{n}.lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        fd, tmp = tempfile.mkstemp(dir=d, prefix=f".{n}.", suffix=".tmp")
        with os.fdopen(fd, "w", newline="") as fh:
            write_fn(fh)
        os.replace(tmp, path)
D = "/home/test/rss/film_reexport/collect/status"
q = [l.split() for l in open("/home/test/rss/film_reexport/collect/q_all.txt")]
ls = subprocess.run(["gsutil", "ls", "-l", "gs://rss-frozen1000-sync/film_reexport/out/*/status.json"], capture_output=True, text=True).stdout.splitlines()
have, stamp = {}, {}
for line in ls:
    parts = line.split()
    if len(parts) == 3 and parts[2].startswith("gs://"):
        sid = parts[2].split("/")[-2]; have[sid] = parts[2]; stamp[sid] = parts[1]
seen_f = f"{D}/_stamps.json"
seen = json.load(open(seen_f)) if os.path.exists(seen_f) else {}
for sid, st in stamp.items():
    if seen.get(sid) != st and os.path.exists(f"{D}/{sid}.json"):
        os.remove(f"{D}/{sid}.json")  # re-run or per-scene retry: fetch again
for fn in os.listdir(D):  # a result deleted from the bucket (re-run, GPU infra retry) is dropped here too
    if fn.endswith(".json") and not fn.startswith("_") and fn[:-5] not in have:
        os.remove(os.path.join(D, fn))
json.dump(stamp, open(seen_f, "w"))
NA = {l.strip() for l in open("/home/test/rss/film_reexport/collect/not_applicable_evalpkg.txt") if l.strip()}
rows = []
for s, pri in q:
    f = f"{D}/{s}.json"
    if s in have and not os.path.exists(f):
        subprocess.run(["gsutil", "-q", "cp", have[s], f])
    r = json.load(open(f)) if os.path.exists(f) else None
    def rest(x): return "" if not x else f"{'ok' if x.get('ok') else 'FAIL'} rigid>{x.get('rigid_over_tol')} soft{x.get('soft_peak_mm')}mm"
    def bag(x): return "" if not x else (json.dumps(x) if not isinstance(x, dict) else " ".join(f"{k.split(':')[0]}:{v}" for k, v in x.items()))
    def l1(x): return "" if not x else f"{'PASS' if x.get('pass') else 'fail'} {x.get('checks')}"
    if r is None:
        na = s in NA
        rows.append([s, pri, "n/a: eval package without an RSS twin (rebuild pipeline)" if na else "pending"] + [""] * 10); continue
    rows.append([s, pri, "ok" if r.get("export_ok") else f"FAIL(exit {r.get('export_exit')})", rest(r.get("rest_base")), rest(r.get("rest_patched")),
                 bag(r.get("bag_base")), bag(r.get("bag_patched")), l1(r.get("l1_base")), l1(r.get("l1_patched")),
                 "; ".join(r.get("regression") or []) or ("false-pass correction" if r.get("l1_false_pass_correction") else "no"),
                 "ACCEPTED" if r.get("accepted") else ("not accepted" if "accepted" in r else ""),
                 r.get("per_scene_override") or "",
                 json.dumps(r.get("counts") or {})])
def write_status(fh):
    w = csv.writer(fh)
    w.writerow(["scene", "priority(1=film_into,2=folded,3=rest)", "export", "rest_base(shipped)", "rest_patched", "bag_base", "bag_patched", "l1_base", "l1_patched", "regression?", "release", "per_scene_override", "export_counts"])
    w.writerows(rows)
locked_write("/home/test/rss/film_reexport/collect/frozen1000_film_reexport_status.csv", write_status)
# unresolved regressions (every per-scene attempt regressed) -> human review (once per scene)
hr = "/home/test/rss/film_reexport/collect/frozen1000_HUMAN_REVIEW_film.csv"
listed = set()
if os.path.exists(hr):
    listed = {r[1] for r in csv.reader(open(hr)) if len(r) > 1}
import datetime
for s, pri in q:
    f = f"{D}/{s}.json"
    if s in listed or not os.path.exists(f):
        continue
    r = json.load(open(f))
    if r.get("per_scene_unresolved"):
        row = [datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), s, "film re-export regression",
               "Film re-export not ACCEPTED in any per-scene setting tried: " + ("; ".join(r.get("regression") or []) or "VERIFY criteria failed")[:300]
               + " | attempts: " + ", ".join(r.get("per_scene_attempts") or []),
               "a) keep the shipped bundle for this scene; b) ship the default film-rule export anyway; c) fix the twin (realistic layout) and re-export",
               "a) keep shipped bundle until the twin is fixed", "film-reexport agent", "open"]
        def append_row(fh, row=row):
            old = list(csv.reader(open(hr))) if os.path.exists(hr) else []
            w = csv.writer(fh)
            if not old:
                old = [["added_utc", "scene_id", "category", "question", "options", "recommendation", "agent", "status"]]
            w.writerows(old + [row])
        locked_write(hr, append_row)
done = [x for x in rows if x[2] != "pending" and not x[2].startswith("n/a")]
reg = [x for x in done if x[9] not in ("no", "false-pass correction")]
print(f"done {len(done)}/{len(rows) - len(NA)} (+{len(NA)} n/a); accepted {sum(1 for x in done if x[10] == 'ACCEPTED')}; NOT accepted {sum(1 for x in done if x[10] == 'not accepted')}; by priority:", {p: sum(1 for x in done if x[1] == p) for p in ("1", "2", "3")},
      "| regressions:", len(reg), "| false-pass corrections:", sum(1 for x in done if x[9] == "false-pass correction"))
for x in reg[:20]: print("  REG", x[0], x[9][:150])
for x in [x for x in done if x[10] == "not accepted"][:20]:
    vf = json.load(open(f"{D}/{x[0]}.json")) if os.path.exists(f"{D}/{x[0]}.json") else {}
    print("  NOT-ACCEPTED", x[0], (x[9] if x[9] not in ("no",) else "criteria: see VERIFY")[:150])
P
gsutil -q cp /home/test/rss/film_reexport/collect/frozen1000_film_reexport_status.csv gs://rss-frozen1000-sync/film_reexport/status_csv/frozen1000_film_reexport_status.csv
[ -f /home/test/rss/film_reexport/collect/frozen1000_HUMAN_REVIEW_film.csv ] && gsutil -q cp /home/test/rss/film_reexport/collect/frozen1000_HUMAN_REVIEW_film.csv gs://rss-frozen1000-sync/film_reexport/status_csv/frozen1000_HUMAN_REVIEW_film.csv
gsutil -q cp /home/test/rss/film_reexport/collect/stale_fix.out gs://rss-frozen1000-sync/film_reexport/status_csv/stale_fix.out

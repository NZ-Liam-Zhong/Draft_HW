"""Poll gs://rss-frozen1000-sync/gallery_out/b55_status/ and mark landed renders in ~/Desktop/frozen1000_gallery_gaps.csv
(flock on ~/Desktop/.frozen1000_gallery_gaps.csv.lock, temp file + os.replace, mode 0664). Exits after all listed scenes have a status."""
import csv, fcntl, os, subprocess, time, tempfile
D = "/home/test/Desktop/frozen1000_gallery_gaps.csv"; LOCK = "/home/test/Desktop/.frozen1000_gallery_gaps.csv.lock"
X = os.path.dirname(os.path.abspath(__file__)); B = "gs://rss-frozen1000-sync/gallery_out/b55_status/"
want = [l.strip() for l in open(X + "/list55.txt") if l.strip()]; done = {}
env = dict(os.environ, CLOUDSDK_STORAGE_PROCESS_COUNT="1")
while True:
    r = subprocess.run(["gsutil", "ls", B], capture_output=True, text=True, env=env)
    new = [u.rsplit("/", 1)[1] for u in r.stdout.split() if u.rsplit("/", 1)[1] in want and u.rsplit("/", 1)[1] not in done]
    upd = {}
    for s in new:
        st = subprocess.run(["gsutil", "cat", B + s], capture_output=True, text=True, env=env).stdout.strip()
        if st: upd[s] = st
    if upd:
        with open(LOCK, "a") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            rows = list(csv.DictReader(open(D))); fields = list(rows[0].keys())
            for row in rows:
                st = upd.get(row["scene_id"])
                if st:
                    row["gallery_status"] = ("rendered 2026-11-13 (batch55, " + st.split()[1] + "); add to gallery") if st.startswith("ok") else ("render FAILED (batch55): " + st[5:])
            fd, tmp = tempfile.mkstemp(dir=os.path.dirname(D), prefix=".gaps_tmp")
            with os.fdopen(fd, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
            os.chmod(tmp, 0o664); os.replace(tmp, D)
        done.update(upd); print(time.strftime("%H:%M:%S"), "updated", len(upd), "total", len(done), flush=True)
    if len(done) >= len(want):
        print("ALL_STATUS", flush=True); break
    time.sleep(300)

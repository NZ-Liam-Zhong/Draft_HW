"""Final pass over both Level 1 CSVs (2026-11-13), under flock:
 1. toolkit_suspect/snippet recomputed for rows whose DOABILITY_L1.md could not be read (laptop gcloud auth expired
    ~03:57 local): one batched fetch of the reports on l4d.
 2. corrected_verdict / held refresh (refresh.py, bucket reads via l4d).
 3. eval rows: empty unmodelled_mechanisms / n_numeric_checks back-filled from frozen1000_eval_unmodelled_mechanisms.csv,
    else "none".
 4. exact duplicate scene rows (same result collected by prio.py and feeder2) dropped, first kept; the old 019fef18 row
    marked superseded by the fresh post-hotfix run."""
import csv, fcntl, json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tsuspect import suspect
from refresh import refresh
import feeder2 as F

DESK = Path.home() / "Desktop"
FL = DESK / "doability_l1_flagged389_results.csv"; RE = DESK / "doability_l1_rest_results.csv"
UM = {r["scene"]: r for r in csv.DictReader(open(DESK / "frozen1000_eval_unmodelled_mechanisms.csv"))}
B = "gs://rss-frozen1000-sync/from_gcp/doability_level1"
V = "rss-fix-l4d.asia-southeast1-c.domino-514406"


def fetch_many(sids):
    """{sid: DOABILITY_L1.md text} via one ssh to l4d."""
    if not sids: return {}
    script = ("import json,subprocess,sys\nfor s in sys.argv[1:]:\n r=subprocess.run(['gcloud','storage','cat',"
              f"'{B}/'+s+'/doability/DOABILITY_L1.md'],capture_output=True,text=True)\n print('MD'+json.dumps([s,r.stdout[:8000]]),flush=True)\n")
    subprocess.run(["ssh", "-o", "BatchMode=yes", V, "cat > /tmp/l1_mdfetch.py"], input=script, text=True)
    out = {}
    for i in range(0, len(sids), 60):
        r = subprocess.run(["ssh", "-o", "BatchMode=yes", V, "python3 /tmp/l1_mdfetch.py " + " ".join(sids[i:i + 60])],
                           capture_output=True, text=True, timeout=1800)
        for l in r.stdout.splitlines():
            if l.startswith("MD"):
                s, t = json.loads(l[2:]); out[s] = t
    return out


def load(p):
    rows = list(csv.reader(open(p))); return rows[0], rows[1:]


def save(p, h, rows):
    tmp = p.with_suffix(".fintmp")
    with open(tmp, "w", newline="") as f:
        w = csv.writer(f); w.writerow(h); w.writerows(rows)
    os.replace(tmp, p)


def main():
    for p in (FL, RE):
        lk = open(p, "a"); fcntl.flock(lk, fcntl.LOCK_EX)
        h, rows = load(p); ix = {c: i for i, c in enumerate(h)}
        for r in rows:
            while len(r) < len(h): r.append("")
        # 1. toolkit_suspect for rows run by this batch with suspect 0 (cheap to recheck all of them)
        need = [r[0] for r in rows if r[ix["toolkit_suspect"]] in ("0", "") and "l4h" not in r[ix["vm"]]]
        md = fetch_many(sorted(set(need)))
        ch = 0
        for r in rows:
            if r[0] in md and md[r[0]]:
                s, snip = suspect(md[r[0]])
                if str(s) != r[ix["toolkit_suspect"]]: ch += 1
                r[ix["toolkit_suspect"]], r[ix["toolkit_snippet"]] = str(s), snip
        # 3. eval back-fill
        if "unmodelled_mechanisms" in ix:
            for r in rows:
                if r[0].startswith("eval_"):
                    u = UM.get(r[0], {})
                    if not r[ix["unmodelled_mechanisms"]].strip():
                        r[ix["unmodelled_mechanisms"]] = u.get("unmodelled_mechanisms") or "none"
                    if r[ix["n_numeric_checks"]] in ("", None) and u.get("n_numeric_checks") not in (None, ""):
                        r[ix["n_numeric_checks"]] = u["n_numeric_checks"]
        # 4. duplicates / supersede
        seen = set(); keep = []
        for r in rows:
            key = (r[0], r[ix["verdict"]], r[ix["doability_l1_first_line"]])
            if key in seen: continue
            seen.add(key); keep.append(r)
        if p == FL:
            sid = "openaoe__raw_019fef18-e4f2-4598-8360-333686684785_seg_2__t0000"
            same = [r for r in keep if r[0] == sid]
            if len(same) == 2 and "SUPERSEDED" not in same[0][ix["held_note"]]:
                same[0][ix["held_note"]] = (same[0][ix["held_note"]] + "; " if same[0][ix["held_note"]] else "") + \
                    "SUPERSEDED by the fresh post-hotfix run (next row; old goal had the hard_drive upside down)"
        save(p, h, keep)
        fcntl.flock(lk, fcntl.LOCK_UN); lk.close()
        print(p.name, "rows", len(keep), "dropped dups", len(rows) - len(keep), "suspect changed", ch, "md fetched", len(md))
        # 2. corrected / held refresh (rewrites the file itself)
        refresh(p, F.ssh, h)


if __name__ == "__main__":
    main()

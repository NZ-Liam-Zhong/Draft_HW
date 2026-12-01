#!/usr/bin/env python3
"""mact_collect.py: collect mech_actuate pool results into one table.

usage: mact_collect.py [--prefix mact_|m4_] [--suffix _e89da8] [--toolkit MD5PREFIX] [--sids FILE] [--out TSV]
  Reads gs://rss-frozen1000-sync/jobpool/out/l2op/mact_*/ (RESULT.md + verdicts.txt).
  Results are SEPARATED BY TOOLKIT (l2tk md5 from RESULT.md): runs on different toolkits are never merged; each
  (toolkit, scene) gets its own rows and the counts are printed per toolkit. --toolkit keeps one toolkit only.
  Within one toolkit the NEWEST result per scene/mechanism/state wins (RESULT.md host/time line), among dirs
  matching --suffix, optionally restricted to the scene ids in --sids (one per line).
Writes a TSV: toolkit, sid, mechanism, type, verdict_start, verdict_goal, combined, note, jobid, reps_start, reps_goal, marginal
(reps_* = repeat counts from mech_actuate --repeats, e.g. 'BREAKS 2/3, WORKS 1/3'; marginal = MARGINAL if the repeats
disagreed in any state, 'stable' if all agreed, '' for old single-run results)
and prints counts per combined verdict and per type.

Combined verdict per mechanism (states = start, goal):
  any BREAKS -> BREAKS; else any DOESNT_HOLD -> DOESNT_HOLD;
  else any WORKS -> WORKS (NO_CHANGE in the other state noted as 'blocked in <state>');
  else any NO_CHANGE -> NO_CHANGE; else NOT_ACTUATABLE.
"""
import argparse, re, subprocess, sys, collections

B = "gs://rss-frozen1000-sync/jobpool/out/l2op"
ORDER = ["BREAKS", "DOESNT_HOLD", "WORKS", "NO_CHANGE", "NOT_ACTUATABLE"]


def sh(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return r.returncode, r.stdout


def combine(vs):
    v = [x for x in vs.values() if x and x != "NOT_RUN"]   # NOT_RUN (timeout/crash) is no verdict
    if not v:
        return "NOT_RUN", ""
    for k in ("BREAKS", "DOESNT_HOLD"):
        if k in v:
            return k, ""
    if "WORKS" in v:
        bl = [s for s, x in vs.items() if x == "NO_CHANGE"]
        return "WORKS", ("blocked in " + ",".join(bl)) if bl else ""
    if "NO_CHANGE" in v:
        return "NO_CHANGE", ""
    return "NOT_ACTUATABLE", ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suffix", default="")
    ap.add_argument("--prefix", default="mact_", help="job id prefix (mact_ = v3 all-scene; m4_ = v4 routine)")
    ap.add_argument("--sids")
    ap.add_argument("--toolkit", default="", help="only results on toolkits whose md5 starts with this")
    ap.add_argument("--out", default="/tmp/mact_collect.tsv")
    a = ap.parse_args()
    want = None
    if a.sids:
        want = {l.strip() for l in open(a.sids) if l.strip() and not l.startswith("#")}
    rc, ls = sh(f"gsutil ls {B}/")
    if rc:
        sys.exit("gsutil ls failed")
    dirs = [d.rstrip("/").rsplit("/", 1)[1] for d in ls.split()
            if "/" + a.prefix in d and d.rstrip("/").endswith(a.suffix)]
    from concurrent.futures import ThreadPoolExecutor

    def fetch(j):
        rc, res = sh(f"gsutil cat {B}/{j}/RESULT.md")
        if rc or not res.startswith("#") or " DONE" not in res.splitlines()[0]:
            return None
        m = re.search(r"(\d{4}-\d\d-\d\dT[\d:]+Z)", res)
        tk = re.search(r"toolkit l2tk_([0-9a-f]{32})", res)
        tk = tk.group(1) if tk else "unknown"
        if not tk.startswith(a.toolkit):
            return None
        rc, vt = sh(f"gsutil cat {B}/{j}/verdicts.txt")
        if rc or not vt.strip():
            return None
        return (m.group(1) if m else "", j, vt, tk)

    # per (scene, mechanism, state) the newest run that actually judged it wins (a run that timed out before a
    # mechanism, or a split --only run, must not hide an older/other real verdict)
    allr = collections.defaultdict(list)
    with ThreadPoolExecutor(8) as ex:
        for r in ex.map(fetch, dirs):
            if not r:
                continue
            sid = r[2].split("\t", 1)[0]
            if want is not None and sid not in want:
                continue
            allr[(r[3], sid)].append(r[:3])
    best = allr
    rows = []
    for (tk, sid), rs in sorted(allr.items()):
        mech = collections.OrderedDict()
        for t, j, vt in sorted(rs):
            for line in vt.splitlines():
                f = line.split("\t")
                if len(f) < 5:
                    continue
                _, n, typ, st, v = f[:5]
                reps = f[5][5:] if len(f) > 6 and f[5].startswith("reps=") else ""
                mg = f[6] if reps else ""
                d = mech.setdefault(n, {"type": typ, "v": {}, "j": {}, "r": {}, "m": {}})
                if v != "NOT_RUN" or st not in d["v"]:
                    d["v"][st] = v; d["j"][st] = j; d["r"][st] = reps; d["m"][st] = mg
        for n, d in mech.items():
            c, note = combine(d["v"])
            js = ",".join(sorted(set(d["j"].values())))
            ms = [m for m in d["m"].values() if m]
            mg = "MARGINAL" if "MARGINAL" in ms else ("stable" if ms else "")
            rows.append([tk, sid, n, d["type"], d["v"].get("start", ""), d["v"].get("goal", ""), c, note, js,
                         d["r"].get("start", ""), d["r"].get("goal", ""), mg])
    with open(a.out, "w") as fo:
        fo.write("toolkit\tsid\tmechanism\ttype\tverdict_start\tverdict_goal\tcombined\tnote\tjobid\treps_start\treps_goal\tmarginal\n")
        for r in rows:
            fo.write("\t".join(r) + "\n")
    print(f"-> {a.out}  (results separated by toolkit, never merged across toolkits)")
    for tk in sorted({r[0] for r in rows}):
        tr = [r[1:] for r in rows if r[0] == tk]
        cnt = collections.Counter(r[5] for r in tr)
        print(f"toolkit l2tk_{tk}: scenes {len({r[0] for r in tr})}  mechanisms {len(tr)}")
        print("  combined: " + "  ".join(f"{k} {cnt[k]}" for k in ORDER + ["NOT_RUN"] if cnt[k]))
        mc = collections.Counter(r[10] or "single-run" for r in tr)
        print("  repeats: " + "  ".join(f"{k} {mc[k]}" for k in ("stable", "MARGINAL", "single-run") if mc[k]))
        bytype = collections.defaultdict(collections.Counter)
        for r in tr:
            bytype[r[2]][r[5]] += 1
        for typ, c in sorted(bytype.items()):
            print(f"    {typ:8s} " + "  ".join(f"{k} {c[k]}" for k in ORDER + ["NOT_RUN"] if c[k]))
    missing = sorted(want - {s for _, s in best}) if want else []
    if missing:
        print(f"no DONE result for {len(missing)}: " + " ".join(missing))


if __name__ == "__main__":
    main()

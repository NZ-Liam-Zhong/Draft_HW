#!/usr/bin/env python3
# s1457: table of the nudge-release diagnostic. usage: tr.py <dir with <jid>/<trial>/robust.json> > tsv
import json, glob, os, sys
d = sys.argv[1]
print("sid\ttrial\tseed\tvariant\tafter_pass\tfirst_fail_step\tfirst_fail_ms\tfinal_failing\tmax_obj@ff\tdp_mm@ff\tmax_obj_end\tdp_end\tdrot_end\terror")
for f in sorted(glob.glob(f"{d}/*/n[0-9][0-9][0-9]/robust.json")):
    R = json.load(open(f)); src = os.path.join(os.path.dirname(os.path.dirname(f)), "source.json")
    sid = json.load(open(src)).get("sid", "?") if os.path.exists(src) else os.path.basename(os.path.dirname(os.path.dirname(f)))
    tr = R.get("diag_trace") or []; ff = R.get("diag_first_fail_step"); dt = R.get("dt") or 0
    atff = next((t for t in tr if t["k"] == ff), {}) if ff else {}
    end = tr[-1] if tr else {}
    v = {0: "instant", 1: "ramp75ms", 2: "horizontal"}.get(R.get("diag_variant"), "?")
    print(f"{sid}\t{R.get('trial')}\t{R.get('seed')}\t{v}\t{R.get('after_pass')}\t{ff}\t{round(ff*dt*1000) if ff else ''}\t"
          f"{R.get('diag_final_failing')}\t{atff.get('max_obj','')}\t{atff.get('dp_mm','')}\t{end.get('max_obj','')}\t{end.get('dp_mm','')}\t{end.get('drot','')}\t{R.get('error','') or ''}")

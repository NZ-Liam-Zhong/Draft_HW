#!/bin/bash
# wc_vm.sh <plan.json> : on a VM, write corrected.json for its flips from the newest re-score run
python3 - "$1" <<'PY'
import json,os,subprocess,sys,socket
plan=json.load(open(sys.argv[1])).get(socket.gethostname(),[])
for s,d,src,reason in plan:
    run=None
    for base in ("/tmp/rs_PM","/tmp/rs_E","/tmp/rs_B"):
        p=f"{base}/{s}/l1/level1_result.json"
        if os.path.exists(p): run=p; break
    if not run: print("NORUN",s); continue
    r=subprocess.run(["python3","/tmp/write_corrected.py",s,run,f"{d} {reason} [re-score 2026-11-13, run {run.split('/')[2]}]","7b210fe6"],capture_output=True,text=True)
    print((r.stdout.strip().splitlines() or [r.stderr[-200:]])[-1])
PY

#!/bin/bash
# test_gate.sh: run the eval object gate with the live and the patched fidelity.py on frozen twin copies
R=/autodl-fs/data/rss/shared/rss_real2sim_pipeline/runner; T=/home/rss/tmp/fidtest; rm -rf $T; mkdir -p $T/new $T/twins
cp $R/fidelity.py $T/new/fidelity.py; python3 /home/rss/tmp/patch_fid.py $T/new/fidelity.py
for tw in "$@"; do cp -a $tw $T/twins/ 2>/dev/null; done
for v in live new; do
  d=$R; [ $v = new ] && d=$T/new
  python3 - $d $T/twins <<'PY'
import sys, importlib.util, os
from pathlib import Path
spec = importlib.util.spec_from_file_location("fid", sys.argv[1] + "/fidelity.py"); f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
for tw in sorted(Path(sys.argv[2]).iterdir()):
    sid = tw.name.rsplit("__", 1)[0]
    src = Path.home() / "rss/sources" / sid
    info = f.eval_objects(src, tw)
    if info is None: print(os.path.basename(sys.argv[1]), tw.name[:40], "not eval"); continue
    g = f.object_gate(info, f.scene_entities(tw, lint_fresh=True), f.read_fidelity(tw))
    print("new " if "fidtest" in sys.argv[1] else "live", tw.name[:45], "FAIL" if g["fail"] else "pass", g.get("missing"), g.get("rigid_as_soft"), g["entity_source"])
PY
done

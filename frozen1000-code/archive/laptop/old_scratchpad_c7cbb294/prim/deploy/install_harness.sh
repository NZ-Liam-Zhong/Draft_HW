#!/bin/bash
# Install the level-2 harness update (grip hold mode, g.press) + primitives on this VM. New sessions only: files are
# written to a temp name and mv'd into place, so running level2.py processes keep the code they loaded.
#   mkdir -p /tmp/prim && gsutil -m cp gs://rss-frozen1000-sync/migrate/primitives/* /tmp/prim/ && bash /tmp/prim/install_harness.sh
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
L2=~/rss/isaac_doab/level2
want_old=b50df37b
for f in level2.py primitives.py; do
  cur=$(md5sum $L2/$f | cut -c1-8)
  [ -f $L2/$f.bak_$cur ] || cp $L2/$f $L2/$f.bak_$cur
  cp "$HERE/$f" $L2/.$f.new && mv -f $L2/.$f.new $L2/$f
done
[ "$(md5sum $L2/../level2/mech_runtime.py | cut -c1-8)" = 1efcec47 ] || echo "WARNING: mech_runtime.py is not 1efcec47"
bash "$HERE/install.sh" >/dev/null   # README / prompt sections for the primitives
python3 - "$L2/README.md" "$HERE/readme_grip.md" <<'PY'
import sys
f, src = sys.argv[1:3]
head = "## Grip mode and force-limited press (harness, 2026-11-12)"
lines = open(f).read().split("\n"); new = open(src).read().strip("\n").split("\n")
out, i, done = [], 0, False
while i < len(lines):
    if lines[i].strip() == head:
        j = i + 1
        while j < len(lines) and not lines[j].startswith("## "):
            j += 1
        out += new + [""]; i, done = j, True; continue
    out.append(lines[i]); i += 1
if not done:
    while out and out[-1] == "": out.pop()
    out += [""] + new + [""]
open(f, "w").write("\n".join(out))
PY
python3 -c "import ast; [ast.parse(open('$L2/'+f).read()) for f in ('level2.py','primitives.py')]"
echo "installed level2.py $(md5sum $L2/level2.py | cut -c1-8) primitives.py $(md5sum $L2/primitives.py | cut -c1-8)"

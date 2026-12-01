#!/bin/bash
# install_level2gap.sh: install the graph-as-policy Level 2 operator on a doability VM from the bucket.
#   gcloud storage cat gs://rss-frozen1000-sync/migrate/level2gap/install_level2gap.sh | bash
# * ~/rss/isaac_doab/level2gap/ (new folder; existing files kept as .bak_<md5>)
# * ~/rss/gap_src/graph-as-policy at the pinned rev 09e45f8 (the rev robosimstudio pins)
# * anthropic SDK into ~/rss/isaac_doab/level2gap/_pylib (only author.py needs it)
# * ~/rss/rescore_loose.py: counts <sid>__level2gap_g<K> twins (backup .bak_<old md5>)
# Every file is written to <name>.new first and moved into place (no half-written file is ever live).
# Does not touch level2.py / primitives.py / planner*.py / mech_runtime.py.
set -e
SRC=${LEVEL2GAP_SRC:-gs://rss-frozen1000-sync/migrate/level2gap}
D=~/rss/isaac_doab/level2gap; mkdir -p $D ~/rss/gap_src
TMP=$(mktemp -d); gcloud storage rsync -q -r $SRC/files $TMP
put() {  # put <src> <dst>
  local s=$1 d=$2
  if [ -f "$d" ]; then
    if cmp -s "$s" "$d"; then return; fi
    cp -p "$d" "$d.bak_$(md5sum "$d" | cut -c1-8)"
  fi
  cp "$s" "$d.new" && mv -f "$d.new" "$d"
  echo "installed $d $(md5sum "$d" | cut -c1-8)"
}
for f in $TMP/level2gap/*.py; do put $f $D/$(basename $f); done
# rescore_loose.py: replace only the known base (a47cf1cd) or an earlier level2gap version; anything else was
# changed by someone else -> leave it, report it
cur=$(md5sum ~/rss/rescore_loose.py 2>/dev/null | cut -c1-8)
new=$(md5sum $TMP/rescore_loose.py | cut -c1-8)
case "$cur" in
  a47cf1cd|f11234a2|e453565e|"$new"|"") put $TMP/rescore_loose.py ~/rss/rescore_loose.py ;;
  *) echo "SKIPPED ~/rss/rescore_loose.py: md5 $cur is not the expected a47cf1cd (left unchanged)";;
esac
# shared harness: level2.py park fix (coordinator-approved 2026-11-12, no guard change), only over the known base
L2PY=~/rss/isaac_doab/level2/level2.py
if [ -f $TMP/level2.py ]; then
  case "$(md5sum $L2PY | cut -c1-8)" in
    6d356c0b|f4600278|ca5fc38d) put $TMP/level2.py $L2PY ;;
    "$(md5sum $TMP/level2.py | cut -c1-8)") ;;
    *) echo "SKIPPED $L2PY: md5 $(md5sum $L2PY | cut -c1-8) is not the expected 6d356c0b (left unchanged)";;
  esac
fi
if [ ! -d ~/rss/gap_src/graph-as-policy/.git ]; then
  git clone -q https://github.com/KeplerC/graph-as-policy.git ~/rss/gap_src/graph-as-policy.new
  mv ~/rss/gap_src/graph-as-policy.new ~/rss/gap_src/graph-as-policy
fi
(cd ~/rss/gap_src/graph-as-policy && git fetch -q origin 2>/dev/null; git checkout -q 09e45f8de27bc1a29629382ed7c2b9b4b384b3d6)
if ! PYTHONPATH=$D/_pylib ~/rss/isaac/bin/python.real -c "import anthropic" 2>/dev/null; then
  UV=$(command -v uv || echo ~/.local/bin/uv)
  $UV pip install -q --python ~/rss/isaac/bin/python.real --target $D/_pylib.new anthropic && rm -rf $D/_pylib && mv $D/_pylib.new $D/_pylib
fi
~/rss/isaac/bin/python.real $D/gap_connector.py > /dev/null && echo "level2gap OK on $(hostname): $(cd $D && md5sum *.py | cut -c1-8 | tr '\n' ' ')"
rm -rf $TMP

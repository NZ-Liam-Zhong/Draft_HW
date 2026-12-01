# release.sh <ids...>: one more build of Azure-content-blocked eval rebuilds (user, 2026-11-09). Keeps everything (moves, no deletes).
cd ~/rss; mkdir -p results_rerun_old
for s in "$@"; do
  [ -f sources/$s/job.json.blocked ] || { echo "$s: no job.json.blocked, skipped"; continue; }
  cp -p sources/$s/previous_attempts.md sources/$s/previous_attempts.md.bak_cfretry
  cat >> sources/$s/previous_attempts.md <<'NOTE'

IMAGE NOTE (retry, 2026-11-09): the last attempt on this clip ended before building anything because the model service
refused an image from the clip. Look at the clip through small pictures: frames scaled to about 640 px wide, one frame
at a time or a contact sheet of at most 6 frames, cropped to the work surface when you only need the objects. Build the
scene fully as usual; do not stop early.
NOTE
  for d in results/${s}__blocked results_incomplete/${s}__codex; do [ -e $d ] && mv $d results_rerun_old/$(basename $d).cf1; done
  mv sources/$s/job.json.blocked sources/$s/job.json && echo "$s: released"
done

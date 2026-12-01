for p in $(pgrep -f "f72a_probe"); do [ "$p" != "$$" ] && kill $p 2>/dev/null; done
gcloud storage cp -q ~/level2op_pkg.tgz gs://rss-frozen1000-sync/migrate/level2op/level2op_pkg.tgz
gcloud storage cat gs://rss-frozen1000-sync/migrate/level2op/level2op_pkg.tgz | md5sum

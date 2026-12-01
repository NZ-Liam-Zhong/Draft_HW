#!/bin/bash
# waits for the 6dd test (pid 3725252), then publishes if ACCEPTED (coordinator approved 05:34Z)
cd ~/rss/film_reexport; S=egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382
while kill -0 3725252 2>/dev/null; do sleep 120; done
bash tools/publish_twinedit.sh $S "existing_parcel_* packed_film = film (the scene's own mailer film 0.5 mm, 2e7 Pa; same material as mailer_01..07, no new number); coordinator-approved 2026-11-15 05:34Z; reason in twin REPORT.md"

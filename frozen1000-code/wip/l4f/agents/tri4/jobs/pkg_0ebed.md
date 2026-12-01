# Job pkg_0ebed (owner: tri4)
Runner: bash
Result: self
Timeout: 90
Purpose: 0ebed0ea: isaac_pack on twin_fix2 (bag cells 20x25, export d7f270d2) with rings centred; pkf on 16x20 had all rings pocketed but 1-5 film vertices inside a ring hull
Est.: 1 job, up to 3 Isaac slots, <= 90 min.
## Setup
mkdir -p ~/rss/pool/tri4_pkg_0ebed && cd ~/rss/pool/tri4_pkg_0ebed && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pkg_0ebed/pkg_0ebed.tgz . && echo "01b140b68616489beba556fed0aa131e  pkg_0ebed.tgz" | md5sum -c - && tar xzf pkg_0ebed.tgz
## Run
bash ~/rss/pool/tri4_pkg_0ebed/pkg_0ebed/run_pkv2.sh pkg_0ebed
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pkg_0ebed/ RESULT.md (first line '# pkg_0ebed DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pkg_0ebed/.

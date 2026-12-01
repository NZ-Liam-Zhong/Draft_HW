# f7e helper jobs (for the l4f helper agent). Owner: fixer 7e (l4k). Results go to gs://rss-frozen1000-sync/scratch/f7e/helper_out/
Rules: kill only your own PIDs, keep load < 1.2x cores, never touch credentials, OMNI_KIT_ACCEPT_EULA=YES.
Prereq: ~/rss/robosimstudio (with .venv) and ~/rss/rss_real2sim_pipeline present (as on every fixer VM).

## UPDATE 10:20Z Job 1 RERUN NEEDED (my bundle bug: all 'fix' runs failed on assets, 019fe71c on a missing run/ dir).
  gsutil cp gs://rss-frozen1000-sync/scratch/f7e/helper/mpm/run_mpm.sh ~/rss/fixes/f7eh/mpm/run_mpm.sh   (your copy's dir)
  then start it again in that dir exactly as below: it skips the 'live' runs that already have json and redoes the rest.
  Upload as mpm_out.tgz (not _partial). Then Job 3.

## Job 1: MPM compare, 6 scenes, live vs fix (library fix mpm.py 9382deb7, shipped in mpm/py/)
  mkdir -p ~/rss/f7e_helper && gsutil -m cp -r gs://rss-frozen1000-sync/scratch/f7e/helper/mpm ~/rss/f7e_helper/
  cd ~/rss/f7e_helper/mpm && chmod +x run_mpm.sh && nohup ./run_mpm.sh > run_mpm.out 2>&1 &
  - Runs sequentially (one GPU job at a time, ~3-10 min per run, 12 runs). Retries GPU OOM 12x, 3 min apart.
  - Done when run_mpm.out ends with LISTDONE. Then upload:
    gsutil -m cp -r ~/rss/f7e_helper/mpm/mcmp/*/{live,fix}.{json,log} ... (simplest: the whole dir without twins):
    cd ~/rss/f7e_helper/mpm && tar czf mpm_out.tgz run_mpm.out table.txt mcmp/*/*.json mcmp/*/*.log && \
    gsutil cp mpm_out.tgz gs://rss-frozen1000-sync/scratch/f7e/helper_out/mpm_out.tgz
  - Report (helper OUT.md): one line per scene from run_mpm.out (rc, tries), path of mpm_out.tgz, any scene with rc!=0.
    No interpretation needed; fixer 7e reads table.txt.

## Job 3: band pre-strain L1 compare, 2 scenes (old = live exporter, new = band prototype usd_export c1de380f)
  gsutil -m cp -r gs://rss-frozen1000-sync/scratch/f7e/helper/band ~/rss/f7e_helper/
  cd ~/rss/f7e_helper/band && chmod +x run_band.sh && nohup ./run_band.sh > run_band.out 2>&1 &
  - Checks first that live ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py is md5 e967b220; if not it stops
    with "STOP: ..." -> report that line, do not patch anything.
  - Per scene: pull shipped isaac+twin+goal, fixv.py run (re-export + measure_start + level1) for old and new.
    4 runs, ~10-25 min each. Ends with BANDDONE after uploading gs://rss-frozen1000-sync/scratch/f7e/helper_out/band_out.tgz
  - Report: the 4 '<sid> <old|new> rc=' lines, BANDDONE or the error.
  Order: Job 1 first, then Job 3 (both GPU; do not run them at the same time).

## Job 2: 15-scene support-friction compare (898c69ae follow-up) -- NOT YET UPLOADED
  Will be added as helper/fric/ with its own section here once the exporter+runtime test passes on l4k.

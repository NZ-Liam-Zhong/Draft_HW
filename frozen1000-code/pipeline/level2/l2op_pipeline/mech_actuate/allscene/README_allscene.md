All-scene mech_actuate queue (prepared 2026-11-17 by l2op, NOT posted; post only after the mech_actuate gate passes).
census.tsv: per released sid (scratch/coordinator/release_scene_md5.tsv @13:56Z): source chosen by mact_source.choose (kit / to_gcp, md5 == release), n mechanisms, types.
mact_all_args.txt: 499 job args (sid[:mech,..]@release_md5) for 462 scenes; scenes > ~1 h est split into chunks.
Post: bash mact_queue.sh -p 4 -T 150 $(cat mact_all_args.txt)
refused.tsv: 282 sids with no bucket copy matching the release md5 (136 eval_* native-layout, 146 RSS released 11-13).
Scripts: census.py <mact_dir> <workdir>, est.py census.tsv, build.py census.tsv out.txt.

# Isaac / PhysX version canary (2026-11-06)

Purpose: know exactly what changes in our pipeline when Isaac Sim, PhysX or the exporter changes.

1. Version stamp (in every export since 2026-11-06)
   - isaac/manifest.json "versions": exporter file fingerprints, the gates' target (Isaac 6.2.0, GPU, TGS), and the
     version-sensitive workarounds applied (articulation-link break-limit scaling, screw-host filter, soft rest cap).
   - isaac/isaac_check.json "versions": the isaacsim, Kit and omni.physx versions the check actually ran on.
2. Canary scenes: canary_set.json (35 passing scenes covering every mechanism, soft kind, articulation, solver).
   - bash canary/run_canary.sh <label>     -> canary/<label>.jsonl (re-export + Isaac check each, via C's export service)
   - python3 canary/compare.py <A> <B>     -> per-scene differences (result, drift, soft motion, mechanisms, breaks)
   - Baseline: label "isaac620_base" (Isaac 6.2.0, exporter of 2026-11-06).
3. Engine probes (canary/probes, run with the Isaac python inside Isaac):
   - synth.py <case> <breakForce>: does a 0.55 kg body on a breakable FixedJoint break? On Isaac 6.2 GPU-TGS the
     *_on_link cases break at 22 N (force summed over 32 position iterations) and hold at ~185 N; free_on_free and
     free_on_world hold at 22 N. If a new version holds at 22 N for *_on_link, the quirk is fixed: remove the exporter's
     articulation_link_break_limits scaling.
   - probe.py / probe2.py <out_dir> <variant>: step an exported stage and print body poses / paper bounds (diagnostics).

Upgrade procedure: run synth.py cases on the new Isaac; run the canary with the new Isaac as a new label; compare with
the baseline; adjust only the workarounds the probes/canary show changed; re-run until the canary matches.

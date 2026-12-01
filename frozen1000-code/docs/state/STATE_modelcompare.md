# Model-comparison experiment (user-approved 2026-11-14 ~20:10Z): harness vs zero-shot across models

## Goal
Show how much our RoboSimStudio harness helps physics modelling, across models. Same 5 scenes, same caps, same scoring.
- Scenes: the 5 simreal sim-vs-real scenes, NAS /mnt/nas/Finished_Scenes/Usable_Scenes_1278/simreal__{2_cube,banana_plate,cabinet,pack_objects,wipe_beam}_ego
- Existing baseline: Astra (Azure gpt-6-astra-5 via Codex, CODEX_HOME k_az) WITH harness, ~1 h single session each
  (status.json: 3 hit the 3600 s cap, pack_objects 3263 s, wipe_beam 3586 s). Logs in each scene's logs/ (agent.jsonl, prompt_build.txt, isaac_*.log).
- New runs (user): Claude Opus 5.5 (claude-opus-5-5, Anthropic API keys k1/k2 on the VMs) and Gemini Argon (user's Gemini API key),
  each in 2 modes: HARNESS (same runner, prompt, 3600 s cap as Astra) and ZERO-SHOT (single prompt from the clip, no harness tools/feedback).
  = 20 runs. Open question for the user: also run Astra zero-shot on these 5 (the ~/Desktop/naive_astra_vs_ours_5.png figure used 5 OTHER clips)?
- Scoring, identical for all: isaac_check (strict/relaxed/fail), drift mm, bodies/joints, L1 validity, and the sim-vs-real comparison
  the simreal scenes were built for (find how it was measured before; reuse exactly).

## Infrastructure (user decisions)
- Run on GCP, SAME project domino-514406 (no new project). VM: rss-fix-l4m (g2-standard-32, 1x L4), started 2026-11-14 ~20:05Z,
  label experiment=model-compare, new external IP 34.177.96.56 (~/.ssh/config updated, backup config.bak_l4m1114).
  l4m is NOT part of frozen-1000 work anymore (orch.py never uses it; its frozen-1000 toolkit is stale, don't use it for that).
  STOP l4m when the runs are done (no idle GPU billing).
- Gemini key: the USER places it on l4m at ~/.gemini-rss/gemini.env (GEMINI_API_KEY=..., chmod 600). Never read/print it.
- The harness lives on the AutoDL creation hosts (C/D/E: /opt/rss/r2 etc., see memory rss-codex-quota-gemini, rss-fable-pilot).
  Laptop copy of prod library: ~/rss_operator_backup_20261109/prod_code. Step 1 is porting runner + library + exporter to l4m and
  proving it reproduces one Astra simreal scene's pipeline end to end (agent-independent parts) before any model run.

## Process
1. Coordinator starts a dedicated VM agent `mcmp` on l4m (key k1 or k2) with this file as its STATE.
2. mcmp writes TEST_PLAN.md (exact model ids, prompts, caps, zero-shot definition, scoring, output table/figure) -> user approves.
3. Only then launch runs (harness runs up to ~4 parallel if the GPU/cores allow; Gemini/Anthropic rate limits are the main risk).
4. Results table + a figure like naive_astra_vs_ours_5.png; final Isaac checks may use the frozen-1000 job pool at low priority (prio 9).
Estimate (given to user): ~half a day to a day wall-clock, in parallel with frozen-1000 work.

## Scope change (user 2026-11-14 ~20:35Z)
ZERO-SHOT runs are PAUSED for now (all models incl. Astra). Do the HARNESS runs only: Opus 5.5 and Gemini Argon, 5 scenes each = 10 runs, compared with the existing Astra harness scenes. Evaluation: physical realism of the scenes (same scoring for all). Azure key not needed for now.

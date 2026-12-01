# Fable 5.2 creation pilot (requested 2026-11-09; waiting for the AutoDL recharge)

1. On E, check the model id. Call GET /v1/models with one key file; the script loads the key into its own
   environment and never prints it. Confirm the Fable 5.2 id. Check that the E Claude CLI version accepts it
   with a 1-turn `claude -p --model <id>` smoke test through RSS_CLAUDE_PROXY. Update the CLI if needed.
2. Run on E with the existing claude agent:
   - RSS_CLAUDE_MODEL=<id>;
   - both key files alternating (RSS_CLAUDE_KEYS);
   - 2 concurrent jobs, the same prompt and gates as Codex.
   - E's clean-up lane keeps its other slots.
3. Scenes: fable_pilot_scenes.json (seed 20261109).
   - 6 head-to-head: clips Codex already built and got accepted in one build.
   - 6 hard: 4 that fail Isaac on D/C plus 2 dropped eval rebuilds.
   - Results go to a separate folder (results_fable/). They do NOT replace delivered scenes.
4. Compare with the Codex builds of the same clips:
   - Isaac pass, tolerance, retries;
   - lint findings;
   - wall and agent time;
   - cost per scene (status.json claude_usage);
   - a side-by-side look at the compare images against the video.
5. Decide whether to use it at scale. Cost reference: Opus 5.5 sessions on E were $4-9.50 each (2 samples).
   Fable is listed at 2.5x Opus 5.5's per-token price.

# Experiment Analysis Scripts

The scripts here are specific to this publication experiment. Shared runners and prompt helpers live under [scripts/experiments/dh_definitional_variability](../../../../scripts/experiments/dh_definitional_variability/). Reusable rationale similarity and embedding helpers live under [scripts/analysis](../../../../scripts/analysis/).

## Production Judge Pilot

From the repository root with `coding-dh-env` active, preview the selected languages, then prepare the evidence snapshot and execute it:

```bash
python public_docs/papers/dh2027/scripts/run_production_judge_pilot.py
python public_docs/papers/dh2027/scripts/run_production_judge_pilot.py --prepare
python public_docs/papers/dh2027/scripts/run_production_judge_pilot.py --execute
```

Only `--execute` makes model calls, after confirmation. The default snapshot is `judge_pilot/evidence_snapshot.json` relative to the experiment directory. It preserves both rendered prompts, ordered evidence, and all 24 independent attempts per selected language, including ineligible attempts. Rerun `--execute` to resume, adding `--retry-failures` only to retry saved failed judge calls.

Selection ranks languages with all 24 revised prompt-service slots saved and at least 12 validated candidates. Four fragmented cases have modal normalized shares below 50%; two strong-agreement cases have shares of at least 75%. Ranking uses the weakest and strongest modal shares respectively, then more eligible candidates and language code to break ties. Baseline terms are attached after selection and do not contribute to those shares. The two judge framings share identical ordered evidence; which framing goes first alternates across languages and judge services. This is a purposive pilot, not a representative estimate.

Outputs live below the local `judge_pilot/` directory, separate from both the English/French experiment and production data.

Preview the second repetition with `--repetition 2`, then add `--execute` to run it. The runner reads the original snapshot, leaves the prompts and settings unchanged, reverses the order of the two framings in each pair, and appends observations with `repetition_index=2`. Do not prepare a new snapshot for this repetition. To resume, rerun the same command with `--repetition 2 --execute`.

Preview the revised prototype with `--framing judge-revised-label-descriptions`, then add `--execute` for both repetitions (96 slots). The other framing names are `judge-labels-only` and `judge-initial-source-descriptions`; omitting `--framing` runs the original pair. All three use the numbered candidate list from the same frozen snapshot. Saved role and prompt IDs are unchanged for resumption. Rerun the same command to resume; add `--retry-failures` only to retry failed slots. [Notebook 03](../notebooks/03_Production_Judge_Pilot.ipynb) audits the saved prompts and compares responses across all three framings.

The [prompt comparison explorer](../../../../html_files/prompt_comparison_explorer.md) and its exporter now live in the core review workflow. The pilot and its saved evidence remain here.

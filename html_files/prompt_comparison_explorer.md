# Prompt Comparison Explorer

From the repository root, activate the project Python environment and export a local snapshot:

```bash
python -m scripts.review.export_prompt_comparison
```

Open [prompt_comparison_explorer.html](prompt_comparison_explorer.html) in your browser and select `prompt_comparison_data.json` from this directory. No server is needed. Regenerate and reselect the file to pick up new attempts.

The header counts candidates and saved attempts across languages for the selected comparison and model filter. The language card counts the visible model rows and shows exact-form term clusters, followed by historical and revised rationale matrices in the same service order. Candidate change filters use Unicode NFKC, case folding, and whitespace normalization, not a judgment of meaning.

The exporter uses the shared historical and revised Digital Humanities prompt sets for two comparisons: minimal versus revised minimal, and historical fluent speaker versus revised fluent scholar. It pairs the latest saved attempt within each selected prompt ID by language code and service. This is a current view of those prompt versions, not the pinned DHQ publication snapshot. A missing candidate and a missing attempt are labeled separately. The generated JSON is ignored by Git, and the page cannot alter review decisions or source data.

Recomputed flags use the shared notebook rules in `scripts/review/review_signals.py`. They are scored on saved candidate and rationale fields, not raw failed completions. English-oriented rationale checks are skipped for both fluent-role prompts. Script disagreement uses only comparable candidate/rationale pairs within each prompt and is not compared across versions when the contributing service set changes. Missing evidence is not treated as a resolved flag. Historical corpus flags remain separate because they summarize multiple historical conditions and include baseline terms.

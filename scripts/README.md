# Transmogrifier Scripts

The scripts are organized by pipeline responsibility. Historical filenames and data columns retain the word `translation`, but generated outputs remain candidate terms until reviewed.

## Structure

| Directory | Responsibility |
| --- | --- |
| [`language_metadata/`](language_metadata/README.md) | Build, reconcile, load, and maintain the shared language inventory |
| [`candidate_generation/`](candidate_generation/README.md) | Query direct services and LLM prompt conditions to generate candidate terms and rationales |
| [`review/`](review/README.md) | Build automated and browser-based review artifacts and apply saved decisions |
| [`analysis/`](analysis/README.md) | Compare candidates, measure disagreement, classify rationales, and build analytical datasets |
| [`publication/`](publication/README.md) | Generate publication-specific figures from committed results |
| `generate_search_terms.py` | Export reviewed and deduplicated terms for downstream retrieval |
| `utils.py` | Shared paths, CSV loading, family lookup, and chart export helpers |

## Pipeline Sequence

```text
language_metadata
  -> candidate_generation
  -> notebook 02 automated signals
  -> review
  -> analysis
  -> generate_search_terms.py
  -> private GitHub retrieval
  -> post-search relevance review
```

Candidate generation can require credentials, paid APIs, local Ollama models, and network access. The committed datasets support review and analysis without regenerating candidates. The separate GitHub collector is intentionally private because distributing bulk collection infrastructure and complete raw exports could facilitate additional surveillance.

## Temporal Fields

Pipeline timestamps name the project event they record:

| Field | Event |
| --- | --- |
| `coding_dh_generated_at_utc` | Coding DH received a candidate response or generation failure. |
| `coding_dh_derived_at_utc` | A grouped search-term or provenance export was materialized. |
| `coding_dh_reviewed_at_utc` | A reviewer confirmed or changed a search-term or retrieval decision. |
| `coding_dh_used_at_utc` | A reviewed term was submitted in a downstream search execution; implemented in the retrieval project rather than this repository. |

Candidate-generation readers accept the legacy `coding_dh_date` column and normalize it to `coding_dh_generated_at_utc`. New writers use the specific field and language metadata retains `coding_dh_date_added` and `coding_dh_date_last_seen` because those names already describe distinct
source-attestation events.

## Recommended Run Order

The full workflow has required stages, review pauses, and optional analytical rebuilds:

| Order | Stage | Run when | Main result |
| --- | --- | --- | --- |
| 1 | `language_metadata.generate_language_codes` | Building or refreshing the shared inventory | Canonical language, script, family, and identifier CSVs |
| 2 | Metadata review scripts | Family sources or assignments changed | Reviewed family metadata layer |
| 3 | Candidate generation | Adding a disciplinary term or deliberately regenerating model outputs | Direct-service and prompt-service candidate files |
| 4 | Notebook 02 | Candidate files changed | Automated review signals and coverage summaries |
| 5 | Candidate review | Automated signals changed or a new term needs review | Saved exclusions and corrections |
| 6 | Analysis scripts and notebooks 03-08 | Reviewed candidates changed | Agreement, disagreement, embedding, and rationale artifacts |
| 7 | `generate_search_terms.py` | Review and disagreement artifacts are complete | Deduplicated, reviewed search strings |
| 8 | Private GitHub retrieval | Search strings changed | Retrieved GitHub objects and overlap tables |
| 9 | Post-search relevance review and notebook 09 | Retrieval finished | Reviewed relevance and visibility findings |

Steps 1-2 are shared across terms. Repeat steps 3-9 for each new source term. Existing committed candidates allow readers to begin at step 4 or later without rerunning paid or nondeterministic services.

## Common Commands

Run commands from the repository root:

```bash
python -m scripts.language_metadata.generate_language_codes
python -m scripts.candidate_generation.generate_translations \
  --terms "Digital Humanities" \
  --variant minimal fluent_scholar github_searcher judge
python -m scripts.review.build_review_explorer_data --term "Digital Humanities"
python -m scripts.analysis.explore_confidence_within_variant --term "Digital Humanities"
python -m scripts.analysis.explore_confidence_across_variants --term "Digital Humanities"
python -m scripts.analysis.explore_disagreements --term "Digital Humanities"
python scripts/generate_search_terms.py --term "Digital Humanities"
```

Each package README documents its internal order, inputs, outputs, and optional maintenance tasks.

The two confidence commands above use the historical Digital Humanities prompt set by default. To analyze the revised set, select it explicitly and write to a separate output directory:

```bash
python -m scripts.analysis.explore_confidence_within_variant --prompt-set revised --output-dir analysis_outputs/dh_revised
python -m scripts.analysis.explore_confidence_across_variants --prompt-set revised --output-dir analysis_outputs/dh_revised
```

These options apply to the two confidence scripts, not to every downstream builder. See [Selecting Prompt Versions](analysis/README.md#selecting-prompt-versions) for exact IDs and cutoff dates, and the [pinned DHQ notebooks](../public_docs/papers/translation-to-transmogrification/notebooks/README.md) for reproducing the historical analysis.

## Search-Term Export

Run `generate_search_terms.py` after candidate review and disagreement analysis. The exporter applies saved exclusions and corrections, deduplicates normalized forms while preserving provenance, and writes the term-level search artifacts under `datasets/candidate_terms/{term_slug}/search_terms/`. Review those terms before passing them to the private GitHub retrieval project.

```bash
python scripts/generate_search_terms.py --term "Digital Humanities"
```

Rebuild the export whenever `manual_exclusions.csv`, disagreement analysis, or term corrections change. Grouped rows record `coding_dh_derived_at_utc`; the browser-reviewed export also records `coding_dh_reviewed_at_utc`.

### Candidate grouping and downstream search IDs

After exporting the browser-reviewed file, refresh its candidate links:

```bash
python scripts/generate_search_terms.py --term "Digital Humanities" --enrich-reviewed
```

`candidate_query_identity.py` supplies stable keys for the reviewed export's `search_term_id`: source concept plus normalized query text. It does not create search occasions or call GitHub. `generate_search_terms.py` exports the query rows, the `search_term_id` / `transmogrifier_id` bridge, and metadata hashes and coverage counts. Newly enriched rows also include a JSON `transmogrifier_ids` list and candidate selection/basis labels.

Current bridge construction matches reviewed query/language rows against candidate **all-history** records. It is labeled `reconstructed_matching_history`; it is not proof of which candidates supported an earlier review or actual search. Export `selection_mode=selected` describes the reviewed query list, not a recorded historical candidate selection.

The separate `searching_for_DH` project freezes the supplied membership for a search occasion, assigns its dated `search_term_id`, and preserves this export's key as `legacy_search_term_id`. It owns preparation, resume, HTTP requests, and result storage. See its [dated ID documentation](../../searching_for_DH/docs/dated_search_term_ids.md). Candidate generation, export materialization, review, input selection, and HTTP request times describe separate events. Existing exports are not rewritten by this documentation update.

## Maintenance and Experiment Scripts

[Candidate data migrations](candidate_generation/migrations/README.md) are on-demand tools for older dataset layouts, not routine pipeline steps. Shared experiment code lives under [scripts/experiments](experiments/); the publication-specific judge pilot is documented with the [DH experiment scripts](../public_docs/papers/dh2027/scripts/README.md). The [Prompt Comparison Explorer](../html_files/prompt_comparison_explorer.md) and its exporter are part of the core review workflow.

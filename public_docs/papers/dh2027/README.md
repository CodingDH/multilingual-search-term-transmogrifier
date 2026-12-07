# DH2027 Paper Materials

This directory contains public-facing figures and supporting materials prepared for the DH2027 submission. The study configuration, saved observations, and paper-specific analyses are kept here, separate from production candidate history. See the [experiment workflow](experiment_workflow.md) and [study scripts](scripts/README.md).

- [01: Prompt Version Comparisons](notebooks/01_Prompt_Version_Comparisons.ipynb)
- [02: Repeatability and Prompt Sensitivity](notebooks/02_Repeatability_and_Prompt_Sensitivity.ipynb)
- [03: Fixed-Evidence Judge Pilot](notebooks/03_Production_Judge_Pilot.ipynb)
- [04: Translation Rationales and Historical Definitions](notebooks/04_From_Translating_to_Defining_DH.ipynb)

Figures intended for the paper should be saved under `figures/` with captions and alt text documented here once the final figure order is established.

[Table 1: Evolution of the Coding DH prompts](figures/table01_prompt_evolution.html) distinguishes production revisions from experimental conditions. Regenerate it from the repository root with `python public_docs/papers/dh2027/build_prompt_evolution_table.py`.

[Figure: Evolution of prompting practices in Coding DH](figures/prompt_evolution.svg). Historical and revised production boxes show verbatim excerpts, with braces indicating placeholders. Experimental boxes summarize the conditions. Brief annotations distinguish changes to the output format, expertise claims, search-task framing, and the treatment of source agreement. Dashed connectors associate experiments with a prompt family; they do not imply chronology. The judge is separated because it evaluates supplied candidates rather than generating them independently.

**Alt text:** Three columns follow Minimal, Fluent Role, GitHub Searcher, and Judge from historical wording to revised production and related experimental conditions. The fluent role branches into speaker-only, scholar-only, and combined conditions. Below a divider, the judge branches into labels only, initial source descriptions, and revised label descriptions.

The [prompt supplement](prompt_supplement.md) provides the complete historical and revised production templates, the five rendered translation-role conditions, and a French judge example with identical ordered candidates across the three framings.

[Figure 2: Repeatability and definition experiments](figures/repeatability_and_definitions_publication.svg). The shared English–French design yielded 400 successful independent observations per task. The cross-task analysis pairs English-target rationales; the historical comparison instead reads English-target generated definitions against Heppler’s Day of DH corpus.

**Alt text:** A shared design branches into 400 candidate-generation observations and 400 definition observations. Both tasks feed a matched comparison of English-target rationales. A separate branch compares English-target generated definitions with 791 historical Day of DH definitions.

The [model provenance record](model_provenance.md) lists requested and recorded model identifiers, local digests, and inference settings for DH2027.

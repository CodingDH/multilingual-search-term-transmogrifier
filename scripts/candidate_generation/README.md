# Candidate Generation

This package generates multilingual candidate terms and rationales from direct translation services, Wikipedia, hosted LLMs, and local Ollama models. A populated response is not treated as proof of linguistic validity.

The production judge uses registry ID `p_jdg_02`, based on the revised source-description pilot. Run it after the independent prompts. Its evidence combines validated candidates from the active independent prompt IDs and saved direct-service terms and Wikipedia labels, even when direct-service requests are disabled. The judge describes provenance and its limits, asks for source attribution, and may select a supplied term or propose a new one. Historical outputs under `p_jdg_01` remain available and are not reused as active judge results.

Independent prompts run one request at a time per hosted provider alongside one local Ollama stream. Local models still run sequentially, and the judge remains serial. CSV writes are serialized and each completed row is saved immediately. After Ctrl+C in concurrent mode, wait for in-flight rows to finish saving before restarting. Do not run two copies against the same output directory.

Set `CODING_DH_SERIAL_LLM=1` to use the previous service order without concurrency. Set `CODING_DH_OLLAMA_DELAY=2` to restore the former two-second pause before each local request; the new default is 0.25 seconds. Neither setting changes prompts or model generation options.

| Module | Purpose |
| --- | --- |
| `generate_translations.py` | Main service orchestrator and output writer |
| `generate_translation_prompts.py` | Run the four prompt conditions |
| `translation_prompts.py` | Prompt templates, service labels, and judge evidence formatting |
| `prompt_registry.py` | Validate and resolve immutable prompt IDs from `datasets/metadata_files/prompt_registry.csv` |
| `translation_services.py` | Direct-service and model clients |
| `data_processing.py` | Parse and normalize service responses |
| `response_schemas.py` | Shared strict Pydantic contracts for candidate and definition responses |
| `response_parsing.py` | Shared strict validation and visibly flagged response recovery |
| `log_errors.py` | Append service error observations without erasing earlier failures |
| `translation_versions.py` | Assign `transmogrifier_id` values and select historical views |

```bash
python -m scripts.candidate_generation.generate_translations
python -m scripts.candidate_generation.generate_translation_prompts
```

The first three prompt conditions generate candidates independently. The judge runs afterward with distinct candidates from those prompts, direct services, and Wikipedia. Outputs are written under `datasets/candidate_terms/{term}/`. Regeneration can differ as models, APIs, and upstream services change, so preserve prompt, model, date, and repository-commit provenance.

Prompt wording and version metadata live in
`datasets/metadata_files/prompt_registry.csv`. Generated candidate and error observations reference its immutable `prompt_id`. Editing an existing registry row after use would rewrite the meaning of historical observations; revised wording therefore requires a new row and identifier. Rerunning unchanged instructions retains the same `prompt_id`; each newly saved observation has its own `transmogrifier_id`.

Candidate-output CSVs preserve successive observations. `translation_versions.py` adds a deterministic `transmogrifier_id` and exposes four explicit read modes: `latest` for routine analysis, `selected` for a reviewed list of IDs, `as_of` for a historical cutoff, and `all_history` for longitudinal work. Generation scripts append observations and return a latest-only view to existing callers. This domain-specific loader belongs in `translation_versions.py`, rather than the general `scripts/utils.py`, because its identity and selection rules apply only to candidate observations.

Each prompt-service CSV is service-local and named `{service}_translations.csv`. It contains common observation keys,
generic generation settings, and fields prefixed by the service named in the filename. The cumulative in-memory generation frame is never persisted whole: foreign-service candidates, baseline terms, mutable family metadata, composite term selections, and temporary `exclude_*` flags remain in their authoritative files. This prevents later services in one run from duplicating all earlier responses. Legacy files can be audited without modification and then migrated atomically. See [Candidate Data Migrations](migrations/README.md) for the on-demand tools.

All prompted candidate services request `candidate_term` and
`candidate_rationale`. The shared Pydantic schema validates both as non-empty strings. Exact requested JSON is recorded as `strict_parse_success`; responses recovered from code fences, surrounding prose, Python-style dictionaries, or historical `translated_term` aliases are recorded as `salvaged_parse_success`. Unusable responses remain in the error history. The service-local CSV columns retain historical names such as `openai_translated_term` for compatibility with existing datasets and notebooks, while each new service response also records its `*_parse_status`. Provider-prefixed `*_raw_response` columns preserve the exact text behind successful strict and salvaged observations. Unusable responses continue to be documented through the pipeline's separate error history.

```bash
python -m scripts.candidate_generation.migrations.normalize_service_observation_files \
  --data-directory datasets --term digital_humanities

python -m scripts.candidate_generation.migrations.normalize_service_observation_files \
  --data-directory datasets --term digital_humanities --apply
```

```python
from scripts.candidate_generation.translation_versions import load_translation_versions

current = load_translation_versions(path, mode="latest")
historical = load_translation_versions(path, mode="all_history")
as_of_submission = load_translation_versions(
    path,
    mode="as_of",
    as_of="2026-11-01",
)
```

`selected` mode accepts a separate DataFrame containing `transmogrifier_id` and, optionally, a boolean `selected` column. The loader never overwrites the historical source file.

## Observation Policies

The default command queries only service-prompt-language cells that do not already have a usable cached output. Loading a cached response is not a new observation and does not establish that the service would return the same value today.

Direct services and LLM services persist each completed language group before continuing. If a run is interrupted, rerun the same command: cached rows are loaded and only missing service-prompt-language cells are requested. The single request active at the moment of interruption may need to be repeated.

Use `--refresh-existing` only when the purpose is to observe the enabled services again. The pipeline re-queries every enabled cell and appends each successful response with a new UTC `coding_dh_generated_at_utc`, even when the visible term and rationale are unchanged:

```bash
python -m scripts.candidate_generation.generate_translations \
  --terms "Digital Humanities" \
  --variant minimal fluent_scholar github_searcher \
  --refresh-existing
```

Prior deterministic failures remain excluded unless `--retry-errors` is also supplied. A complete longitudinal refresh normally uses both flags:

```bash
python -m scripts.candidate_generation.generate_translations \
  --terms "Digital Humanities" \
  --variant minimal fluent_scholar github_searcher \
  --refresh-existing --retry-errors
```

Refreshes can incur substantial API cost. Error logs are historical observation tables as well: a repeated failure receives a new timestamp and identifier rather than replacing the earlier record.

`coding_dh_generated_at_utc` records when Coding DH observed the service response or failure. Provider fields such as `openai_created` and `ollama_created_at` remain separate source-reported timestamps. Legacy files with `coding_dh_date` are normalized to the specific generation field when loaded and are rewritten to the current schema only when the pipeline next updates that file.

Errors remain physically separate from successful model-output CSVs.
`error_observation_id` names one dated failure event; no stored
`latest_error_observation_id` is maintained. Historical failure analyses can read all error events. A future recovery analysis would compare dated success and error histories on demand.

During a command that runs several prompt variants, prompt-invariant services (Wikipedia and direct translation services) are refreshed once and then reused as evidence for the remaining prompt conditions. Each selected LLM prompt condition is refreshed independently.

Wikipedia refreshes append a complete dated language snapshot rather than only the productive interlanguage labels. Blank rows record that no label was present at that observation time, allowing later additions, edits, and removals to be reconstructed. Without `--refresh-existing`, the pipeline reuses the latest stored Wikipedia snapshot.

## Before Running

1. Build or load `datasets/metadata_files/language_codes_comprehensive.csv`.
2. Configure the data directory and credentials described in the repository README.
3. Start Ollama and install the documented local models if local services are enabled.
4. Decide whether the run is a new experiment or an intentional regeneration of an existing term. Existing API outputs should not be overwritten casually because model behavior changes over time.

## Recommended Order

`generate_translations.py` is the reproducible command-line entry point. The
current rerun contains three independent prompts:

```bash
python -m scripts.candidate_generation.generate_translations \
  --terms "Digital Humanities" \
  --variant minimal fluent_scholar github_searcher
```

Run the three independent conditions first, then run `judge`. The registry selects `p_jdg_02` for revised production; `p_jdg_01` remains available for historical analysis. A rerun of `p_jdg_02` with refreshed upstream evidence is a new observation, not a new prompt version.

Large runs may be divided by infrastructure, but do not include `judge` in either independent-generation command. A complete split run uses this order:

```bash
# 1. Generate direct-service and Wikipedia evidence without LLM calls.
python -m scripts.candidate_generation.generate_translations \
  --terms "Digital Humanities" --variant minimal \
  --no-openai --no-claude --no-gemini --no-deepseek \
  --no-ollama --no-gemma --no-qwen --no-mistral

# 2. Generate the three independent local-model conditions.
python -m scripts.candidate_generation.generate_translations \
  --terms "Digital Humanities" --ollama-only \
  --variant minimal fluent_scholar github_searcher

# 3. Generate the three independent hosted-model conditions.
python -m scripts.candidate_generation.generate_translations \
  --terms "Digital Humanities" --api-only \
  --variant minimal fluent_scholar github_searcher

```

`generate_translation_prompts.py` provides the older interactive interface to the same prompt experiment. Use either that interface or the explicit CLI commands above, not both for the same run.

## Output Order

Direct-service and Wikipedia files are prompt invariant and live under
`direct_services/`. LLM outputs live under `prompt_services/`, with one file per service and prompt condition encoded by `prompt_id` in each row. Error logs are written separately so explicit failures remain distinguishable from populated but questionable candidates.

After generation, run notebook 02 before building the browser review dataset. Notebook 02 creates the automated review signals consumed by `scripts.review.build_review_explorer_data`.

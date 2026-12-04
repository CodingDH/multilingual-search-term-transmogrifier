# Digital Humanities Definitional Variability Experiment

This directory isolates controlled candidate-generation and definition repetitions from canonical pipeline output under `datasets/candidate_terms/`. Experimental observations must not participate in routine latest-version selection.

The notebooks follow the paper’s analytical order, not execution chronology:

1. [Prompt Version Comparisons: genealogy and production revisions](notebooks/01_Prompt_Version_Comparisons.ipynb)
2. [Repeatability and Prompt Sensitivity: within-role and between-role variation](notebooks/02_Repeatability_and_Prompt_Sensitivity.ipynb)
3. [From Translating to Defining DH: matched rationales, then generated definitions versus Heppler](notebooks/04_From_Translating_to_Defining_DH.ipynb)

The [Production Judge Pilot](notebooks/03_Production_Judge_Pilot.ipynb) supports Experiment 1; it is not a fourth paper experiment.

One `experiment_id` identifies the study; models and repetitions accumulate within that experiment without separate pilot or batch labels. The repeatability notebook keeps model identity visible throughout staged normalization, descriptive length measures, lexical similarity, local text-reuse alignment, masking, and semantic analysis. Masked and unmasked TF-IDF comparisons use one vocabulary and set of inverse-document-frequency weights. Fightin' Words and Dunning log-likelihood are reserved for adequately repeated aggregated corpora rather than interpreted as pairwise similarity. Shared pipeline notebooks remain in the repository-level `notebooks/` directory.

Build the English-target embedding comparison from the locally cached multilingual model:

```bash
python -m scripts.experiments.dh_definitional_variability.build_embedding_analysis
```

The script embeds only English-target rationales, compares matched translation and definition rationales, and locates each rationale's nearest definitions in `datasets/dayofquotes_full.csv`. It writes vectors, row metadata, nearest-neighbor tables, summary similarities, truncation flags, and model provenance under `datasets/derived/embeddings/`. Add `--force` to replace older artifacts that included French-target rows. The original experiment outputs remain unchanged.

Preview the complete experiment without writing files:

```bash
python -m scripts.experiments.dh_definitional_variability.run_experiment \
  --config experiments/dh_definitional_variability/config.json
```

To check the workflow with a small local subset, limit the models and repetitions:

```bash
python -m scripts.experiments.dh_definitional_variability.run_experiment \
  --config experiments/dh_definitional_variability/config.json \
  --models llama gemma qwen mistral \
  --repetitions 2
```

After confirming the plan, start Ollama and execute the subset:

```bash
python -m scripts.experiments.dh_definitional_variability.run_experiment \
  --config experiments/dh_definitional_variability/config.json \
  --models llama gemma qwen mistral \
  --repetitions 2 \
  --execute
```

The full independent run uses all eight configured models, five prompt roles,
two tasks, two languages, and five repetitions, producing 800 planned
observations:

```bash
python -m scripts.experiments.dh_definitional_variability.run_experiment \
  --config experiments/dh_definitional_variability/config.json \
  --execute
```

Local requests require Ollama; hosted requests use credentials from the shared
`apikey` store. The command records immutable local-model digests and hosted
model identifiers, then asks for `RUN` before making requests. Rerunning the
same command skips successful conditions and refuses to mix changed prompts,
model tags, or generation settings into the experiment. Add
`--retry-failures` only when failed attempts should be requested again.

Network failures, incomplete model responses, and response-parsing failures are
recorded as attempts. A Pydantic `ValidationError` raised while constructing or
decoding a client message stops the run immediately without writing a
row because it indicates a code or client-contract problem rather than observed
model behavior.

Expected conditions remain in memory rather than being duplicated in a plan dataset. Every written observation carries its experiment, prompt, model, settings, timestamps, and repetition provenance. Rerunning the command skips successful conditions and appends only missing repetitions or models.

Each response occupies one row and uses the same generic output fields across models. Candidate-generation rows use `candidate_term` and `candidate_rationale`; definition rows use `definition` and `definition_rationale`. A condition is identified by its experiment, task, language, model, prompt role, and repetition. The experiment does not add batch, cell, or observation identifiers.

All providers receive prompt-based JSON instructions rather than provider-specific structured-output enforcement. The same shared Pydantic schemas validate responses after generation. `parse_status` distinguishes exact schema compliance (`strict_parse_success`), visibly repaired output (`salvaged_parse_success`), and unusable output (`parse_failure`). Raw responses remain available in every case; salvaged output is never silently treated as strict compliance.

Responses are appended to stable files under `datasets/model_outputs/`, grouped by service and prompt role. For example, `llama_minimal.csv` contains both candidate-generation and definition rows, distinguished by `task_type`. Translation and definition judge rows share `llama_judge.csv`.

After all 800 independent observations are complete, preview and run the judge stage:

```bash
python -m scripts.experiments.dh_definitional_variability.run_judges \
  --config experiments/dh_definitional_variability/config.json

python -m scripts.experiments.dh_definitional_variability.run_judges \
  --config experiments/dh_definitional_variability/config.json \
  --execute
```

The judge command refuses to proceed when any independent condition is missing. The default `source_labels` condition creates 160 judge observations and writes the exact ordered evidence and source labels supplied to them in `datasets/judge_evidence.csv`. Translation judges receive the experimental candidates plus the current English or French terms from Google Translate, EasyNMT, Lingvanex, and Wikipedia declared in `config.json`. Exact duplicate terms are shown once with all supporting sources. Definition judges receive only experimental definitions because the fixed translation services supply labels rather than disciplinary definitions. Judge prompt version 2 requests a selected or newly proposed translation or definition and a rationale without prescribing the rationale's language. The initial judge run, whose prompt explicitly required the target language, is retained as the separate `judge_target_language` condition with evidence in `datasets/judge_evidence_target_language.csv`.

The optional `source_descriptions` condition holds the GitHub-research role, candidate evidence, evidence order, models, generation settings, and repetitions constant while adding descriptions of each model, prompt role, machine-translation service, or community-curated source. It writes separate `judge_source_descriptions` model-output files and `datasets/judge_evidence_source_descriptions.csv`, allowing the analysis to measure how preassigned source authority changes selections and rationales without altering the completed label-only judge.

```bash
python -m scripts.experiments.dh_definitional_variability.run_judges \
  --config experiments/dh_definitional_variability/config.json \
  --judge-condition source_descriptions \
  --execute
```

Experimental files remain under this directory and never participate in routine latest-version selection for canonical candidate data.

# Model Provenance: From Defining to Prompting Digital Humanities

This record distinguishes models used to generate research data from tools used to assist the author. Model identifiers below describe saved research runs, not the providers’ current model catalogs. A requested alias is not an immutable version. See the [prompt supplement](prompt_supplement.md) for instructions and the [DHQ appendix](../translation-to-transmogrification/appendix_llm_prompts_and_settings.md) for the historical production configuration.

## English–French repeatability and definition study

Identifiers and settings below are from successful saved observations. Requested settings are not guarantees of deterministic output.

| Service | Provider | Requested model | Returned model | Local digest | Temperature | Recorded top-p | Output limit | Recorded reasoning configuration |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| claude | `anthropic` | `claude-sonnet-4-5` | `claude-sonnet-4-5-20250929` | Not recorded | `0` | `1` | `2048` | Not recorded |
| deepseek | `deepseek` | `deepseek-chat` | `deepseek-flash` | Not recorded | `0` | `1` | `2048` | Not recorded |
| gemini | `gemini` | `gemini-2.5-flash` | `gemini-2.5-flash` | Not recorded | `0` | `1` | `2048` | `provider_default`, `thinking_budget=0` |
| gemma | `ollama` | `gemma3:12b` | `gemma3:12b` | `f4031aab637d1ffa37b42570452ae0e4fad0314754d17ded67322e4b95836f8a` | `0` | `1` | `2048` | Not recorded |
| llama | `ollama` | `llama3.1:latest` | `llama3.1:latest` | `46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e` | `0` | `1` | `2048` | Not recorded |
| mistral | `ollama` | `mistral:7b` | `mistral:7b` | `6577803aa9a036369e481d648a2baebb381ebc6e897f2bb9a766a2aa7bfbc1cf` | `0` | `1` | `2048` | Not recorded |
| openai | `openai` | `gpt-4o` | `gpt-4o-2024-08-06` | Not recorded | `0` | `1` | `2048` | Not recorded |
| qwen | `ollama` | `qwen2.5:7b` | `qwen2.5:7b` | `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e` | `0` | `1` | `2048` | Not recorded |

Successful observation counts by task: `candidate_generation`: 400, `definition`: 400, `definition_judge`: 240, `translation_judge`: 240.

## Fixed-evidence production judge pilot

Identifiers and settings below are from successful saved observations. Requested settings are not guarantees of deterministic output.

| Service | Provider | Requested model | Returned model | Local digest | Temperature | Recorded top-p | Output limit | Recorded reasoning configuration |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| claude | `anthropic` | `claude-sonnet-4-5` | `claude-sonnet-4-5-20250929` | Not recorded | `0` | `1` | `2048` | Not recorded |
| deepseek | `deepseek` | `deepseek-chat` | `deepseek-flash` | Not recorded | `0` | `1` | `2048` | Not recorded |
| gemini | `gemini` | `gemini-2.5-flash` | `gemini-2.5-flash` | Not recorded | `0` | `1` | `2048` | `thinking_budget=0` |
| gemma | `ollama` | `gemma3:12b` | `gemma3:12b` | `f4031aab637d1ffa37b42570452ae0e4fad0314754d17ded67322e4b95836f8a` | `0` | `1` | `2048` | Not recorded |
| llama | `ollama` | `llama3.1:latest` | `llama3.1:latest` | `46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e` | `0` | `1` | `2048` | Not recorded |
| mistral | `ollama` | `mistral:7b` | `mistral:7b` | `6577803aa9a036369e481d648a2baebb381ebc6e897f2bb9a766a2aa7bfbc1cf` | `0` | `1` | `2048` | Not recorded |
| openai | `openai` | `gpt-4o` | `gpt-4o-2024-08-06` | Not recorded | `0` | `1` | `2048` | Not recorded |
| qwen | `ollama` | `qwen2.5:7b` | `qwen2.5:7b` | `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e` | `0` | `1` | `2048` | Not recorded |

Successful observation counts by task: `translation_judge`: 288.

## Multilingual Production Comparisons

The [prompt registry](../../../datasets/metadata_files/prompt_registry.csv) defines the historical and revised prompt IDs. The table reports distinct saved model identifiers by service and prompt set. These are recorded values, not a claim that aliases, settings, or execution environments were held fixed. Per-observation settings and timestamps are in the [production service files](../../../datasets/candidate_terms/digital_humanities/prompt_services/).

| Service | Historical production | Revised production |
| --- | --- | --- |
| claude | `claude-sonnet-4-5-20250929` | `claude-sonnet-4-5-20250929` |
| deepseek | `deepseek-v4-flash` | `deepseek-flash` |
| gemini | `gemini-2.5-flash` | `gemini-2.5-flash` |
| gemma | `gemma3:12b` | `gemma3:12b` |
| llama | `llama3.1:latest` | `llama3.1:latest` |
| mistral | `mistral:7b` | `mistral:7b` |
| openai | `gpt-4o-2024-08-06` | `gpt-4o-2024-08-06` |
| qwen | `qwen2.5:7b` | `qwen2.5:7b` |

## Text Analysis

The paper uses TF-IDF for lexical comparison and `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` for embedding analysis. Notebook 04 also tests `sentence-transformers/all-MiniLM-L6-v2` as a sensitivity check. These encoders represent existing texts; they do not generate the research rationales.

## Authoring and Implementation Assistance

OpenAI ChatGPT and Codex assisted with computational implementation, exploratory analysis, visualization, and manuscript drafting and revision. These tools are distinct from the logged research runs above. This page does not assign exact underlying model versions to those assistive sessions. The author reviewed the resulting materials and takes responsibility for the work.

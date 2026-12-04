# Coding DH Prompt Supplement

Production templates are reproduced verbatim from the registry. Braces mark runtime placeholders. The experimental examples are rendered for French (ISO fr).

## Minimal

### Historical production: `p_min_01`

**System message**

No system message.

**User message**

~~~text
Translate '{term_source}' into {language_name} (ISO {language_code}). Reply in JSON: {"translated_term": "...", "translation_rationale": "..."}
~~~

### Revised production: `p_min_02`

**System message**

No system message.

**User message**

~~~text
Translate '{term_source}' into {language_name} (ISO {language_code}). Provide your translation and rationale. Return ONLY valid JSON with no other text in this format: {"candidate_term": "...", "candidate_rationale": "..."}
~~~

## Fluent role

### Historical production: `p_fsp_01`

**System message**

~~~text
You are a {term_source} scholar who speaks many languages.
~~~

**User message**

~~~text
Translate '{term_source}' into {language_name} (ISO code: {language_code}).

Write your rationale in {language_name}, not English. (If the target language is English, write in English.) Writing in {language_name} demonstrates deep understanding of both the language and the term.

IMPORTANT: Return ONLY valid JSON with no other text. Use this exact format:
{"translated_term": "...", "translation_rationale": "..."}
~~~

### Revised production: `p_fsc_01`

**System message**

~~~text
You are a {term_source} scholar and a fluent {language_name} speaker.
~~~

**User message**

~~~text
Translate '{term_source}' into {language_name} (ISO {language_code}). Provide your translation and rationale in {language_name}. Return ONLY valid JSON with no other text in this format: {"candidate_term": "...", "candidate_rationale": "..."}
~~~

## GitHub searcher

### Historical production: `p_ghs_01`

**System message**

~~~text
You are a researcher studying {term_source} communities on GitHub. Because GitHub spans many language communities, you need to translate {term_source} into multiple languages to identify relevant activity on the platform.
~~~

**User message**

~~~text
Translate '{term_source}' into {language_name} (ISO code: {language_code}). This translation will be used as a search query to find '{term_source}' scholarship on GitHub — including repositories, users, issues, and topics.

IMPORTANT: Return ONLY valid JSON with no other text. Use this exact format:
{"translated_term": "...", "translation_rationale": "..."}
~~~

### Revised production: `p_ghs_02`

**System message**

~~~text
You are a researcher studying {term_source} coding communities on GitHub. Because GitHub is a global platform, you need to translate {term_source} into {language_name} for use as a search query to identify relevant activity across repositories, users, issues, and topics.
~~~

**User message**

~~~text
Translate '{term_source}' into {language_name} (ISO {language_code}). Provide your translation and rationale. Return ONLY valid JSON with no other text in this format: {"candidate_term": "...", "candidate_rationale": "..."}
~~~

## Judge

### Historical production: `p_jdg_01`

**System message**

~~~text
You are a {term_source} scholar who speaks many languages.
~~~

**User message**

~~~text
Your task is to judge the following proposed translations of the academic term '{term_source}' into {language_name} (ISO code: {language_code}), then either select the best one or generate an improved translation. Please explain your evaluation rationale.

{judge_evidence}

As a reminder, your goal is to judge these translations, noting where sources agreed or diverged. Then you should select the best translation or generate a new one if none are satisfactory. Please provide your reasoning for your evaluation.

IMPORTANT: Return ONLY valid JSON with no other text. Use this exact format:
{"translated_term": "...", "translation_rationale": "..."}
~~~

### Revised production: `p_jdg_02`

**System message**

~~~text
You are a researcher studying {term_source} coding communities on GitHub. Because GitHub is a global platform, you need to evaluate potential translations of {term_source} into {language_name} for use as a search query to identify relevant activity across repositories, users, issues, and topics.
~~~

**User message**

~~~text
Here are candidate terms for '{term_source}' in {language_name} (ISO {language_code}).

Source descriptions:
{source_descriptions}

Candidates:
{ordered_candidates}

Select one supplied candidate or propose a new one if none is suitable. Explain why the term might be useful as a GitHub query and what remains uncertain.

In your rationale, state whether you selected or proposed the term. If you selected a candidate, identify only the sources listed for that form. If you proposed a new term, explain why the supplied candidates were unsuitable.

The source descriptions provide information about how the candidates were obtained or generated. Agreement among sources does not necessarily constitute independent corroboration. No candidate has been tested as a GitHub query for this evaluation. The github_searcher label describes how a candidate was generated, not how it performed. Do not infer established usage or successful retrieval from source agreement alone.

Return ONLY valid JSON with no other text in this format:
{"candidate_term": "...", "candidate_rationale": "..."}
~~~

## Role decomposition: independent translation experiment

### Minimal

**System message**

No system message.

**User message**

~~~text
Translate 'Digital Humanities' into French (ISO fr). Provide your translation and rationale. Return ONLY valid JSON with no other text: {"candidate_term": "...", "candidate_rationale": "..."}
~~~

### Fluent speaker

**System message**

~~~text
You are a fluent French speaker.
~~~

**User message**

~~~text
Translate 'Digital Humanities' into French (ISO fr). Provide your translation and rationale in French. Return ONLY valid JSON with no other text: {"candidate_term": "...", "candidate_rationale": "..."}
~~~

### Scholar

**System message**

~~~text
You are a Digital Humanities scholar.
~~~

**User message**

~~~text
Translate 'Digital Humanities' into French (ISO fr). Provide your translation and rationale. Return ONLY valid JSON with no other text: {"candidate_term": "...", "candidate_rationale": "..."}
~~~

### Fluent scholar

**System message**

~~~text
You are a Digital Humanities scholar and a fluent French speaker.
~~~

**User message**

~~~text
Translate 'Digital Humanities' into French (ISO fr). Provide your translation and rationale in French. Return ONLY valid JSON with no other text: {"candidate_term": "...", "candidate_rationale": "..."}
~~~

### Github searcher

**System message**

~~~text
You are a researcher studying Digital Humanities coding communities on GitHub. Because GitHub is a global platform, you need to translate Digital Humanities into French for use as a search query to identify relevant activity across repositories, users, issues, and topics.
~~~

**User message**

~~~text
Translate 'Digital Humanities' into French (ISO fr). Provide your translation and rationale. Return ONLY valid JSON with no other text: {"candidate_term": "...", "candidate_rationale": "..."}
~~~

## Fixed-evidence judge pilot: French

These are the saved messages for Llama, repetition 1. Each condition received the same ordered candidates and source labels; the framing and evaluation instructions differ.

### Labels only

**System message**

~~~text
You are a researcher studying Digital Humanities coding communities on GitHub. Because GitHub is a global platform, you need to evaluate potential translations of Digital Humanities into French for use as a search query to identify relevant activity across repositories, users, issues, and topics.
~~~

**User message**

~~~text
Here is a series of potential translations of 'Digital Humanities' into French (ISO fr).

1. Humanités numériques - Sources: EasyNMT, Google Translate, Lingvanex, Wikipedia, claude/fluent_scholar, claude/minimal, deepseek/fluent_scholar, deepseek/minimal, gemini/fluent_scholar, gemini/minimal, gemma/fluent_scholar, gemma/github_searcher, gemma/minimal, llama/fluent_scholar, llama/minimal, mistral/fluent_scholar, mistral/github_searcher, mistral/minimal, openai/fluent_scholar, openai/minimal, qwen/fluent_scholar, qwen/github_searcher, qwen/minimal
2. Humanités Numériques - Sources: gemini/github_searcher, openai/github_searcher
3. humanités numériques - Sources: claude/github_searcher, deepseek/github_searcher

Select one of these translations or propose a new translation if none is suitable. Provide your translation and rationale. Return ONLY valid JSON with no other text: {"candidate_term": "...", "candidate_rationale": "..."}
~~~

### Initial source descriptions

**System message**

~~~text
You are a researcher studying Digital Humanities coding communities on GitHub. Because GitHub is a global platform, you need to evaluate potential translations of Digital Humanities into French for use as a search query to identify relevant activity across repositories, users, issues, and topics.
~~~

**User message**

~~~text
Here is a series of potential translations of 'Digital Humanities' into French (ISO fr).

Source descriptions:
- claude/fluent_scholar: hosted LLM by Anthropic; model asked to respond as both a scholar and a fluent speaker
- claude/github_searcher: hosted LLM by Anthropic; model framed as a researcher constructing multilingual GitHub searches
- claude/minimal: hosted LLM by Anthropic; bare instruction with no system-role framing
- deepseek/fluent_scholar: hosted LLM by DeepSeek; model asked to respond as both a scholar and a fluent speaker
- deepseek/github_searcher: hosted LLM by DeepSeek; model framed as a researcher constructing multilingual GitHub searches
- deepseek/minimal: hosted LLM by DeepSeek; bare instruction with no system-role framing
- EasyNMT: neural machine translation using Helsinki-NLP models
- gemini/fluent_scholar: hosted LLM by Google; model asked to respond as both a scholar and a fluent speaker
- gemini/github_searcher: hosted LLM by Google; model framed as a researcher constructing multilingual GitHub searches
- gemini/minimal: hosted LLM by Google; bare instruction with no system-role framing
- gemma/fluent_scholar: open-weight LLM running locally through Ollama; model asked to respond as both a scholar and a fluent speaker
- gemma/github_searcher: open-weight LLM running locally through Ollama; model framed as a researcher constructing multilingual GitHub searches
- gemma/minimal: open-weight LLM running locally through Ollama; bare instruction with no system-role framing
- Google Translate: automated machine translation by Google
- Lingvanex: automated machine translation by Lingvanex
- llama/fluent_scholar: open-weight LLM running locally through Ollama; model asked to respond as both a scholar and a fluent speaker
- llama/minimal: open-weight LLM running locally through Ollama; bare instruction with no system-role framing
- mistral/fluent_scholar: open-weight LLM running locally through Ollama; model asked to respond as both a scholar and a fluent speaker
- mistral/github_searcher: open-weight LLM running locally through Ollama; model framed as a researcher constructing multilingual GitHub searches
- mistral/minimal: open-weight LLM running locally through Ollama; bare instruction with no system-role framing
- openai/fluent_scholar: hosted LLM by OpenAI; model asked to respond as both a scholar and a fluent speaker
- openai/github_searcher: hosted LLM by OpenAI; model framed as a researcher constructing multilingual GitHub searches
- openai/minimal: hosted LLM by OpenAI; bare instruction with no system-role framing
- qwen/fluent_scholar: open-weight LLM running locally through Ollama; model asked to respond as both a scholar and a fluent speaker
- qwen/github_searcher: open-weight LLM running locally through Ollama; model framed as a researcher constructing multilingual GitHub searches
- qwen/minimal: open-weight LLM running locally through Ollama; bare instruction with no system-role framing
- Wikipedia: community-curated term from Wikipedia interlanguage links (human editorial consensus, not machine translation)

1. Humanités numériques - Sources: EasyNMT, Google Translate, Lingvanex, Wikipedia, claude/fluent_scholar, claude/minimal, deepseek/fluent_scholar, deepseek/minimal, gemini/fluent_scholar, gemini/minimal, gemma/fluent_scholar, gemma/github_searcher, gemma/minimal, llama/fluent_scholar, llama/minimal, mistral/fluent_scholar, mistral/github_searcher, mistral/minimal, openai/fluent_scholar, openai/minimal, qwen/fluent_scholar, qwen/github_searcher, qwen/minimal
2. Humanités Numériques - Sources: gemini/github_searcher, openai/github_searcher
3. humanités numériques - Sources: claude/github_searcher, deepseek/github_searcher

Select one of these translations or propose a new translation if none is suitable. Provide your translation and rationale. Return ONLY valid JSON with no other text: {"candidate_term": "...", "candidate_rationale": "..."}
~~~

### Revised label descriptions

**System message**

~~~text
You are a researcher studying Digital Humanities coding communities on GitHub. Because GitHub is a global platform, you need to evaluate potential translations of Digital Humanities into French for use as a search query to identify relevant activity across repositories, users, issues, and topics.
~~~

**User message**

~~~text
Here are candidate terms for 'Digital Humanities' in French (ISO fr).

Source descriptions:
- claude/fluent_scholar: hosted LLM by Anthropic; model asked to respond as both a scholar and a fluent speaker
- claude/github_searcher: hosted LLM by Anthropic; model framed as a researcher constructing multilingual GitHub searches
- claude/minimal: hosted LLM by Anthropic; bare instruction with no system-role framing
- deepseek/fluent_scholar: hosted LLM by DeepSeek; model asked to respond as both a scholar and a fluent speaker
- deepseek/github_searcher: hosted LLM by DeepSeek; model framed as a researcher constructing multilingual GitHub searches
- deepseek/minimal: hosted LLM by DeepSeek; bare instruction with no system-role framing
- EasyNMT: neural machine translation using Helsinki-NLP models
- gemini/fluent_scholar: hosted LLM by Google; model asked to respond as both a scholar and a fluent speaker
- gemini/github_searcher: hosted LLM by Google; model framed as a researcher constructing multilingual GitHub searches
- gemini/minimal: hosted LLM by Google; bare instruction with no system-role framing
- gemma/fluent_scholar: open-weight LLM running locally through Ollama; model asked to respond as both a scholar and a fluent speaker
- gemma/github_searcher: open-weight LLM running locally through Ollama; model framed as a researcher constructing multilingual GitHub searches
- gemma/minimal: open-weight LLM running locally through Ollama; bare instruction with no system-role framing
- Google Translate: automated machine translation by Google
- Lingvanex: automated machine translation by Lingvanex
- llama/fluent_scholar: open-weight LLM running locally through Ollama; model asked to respond as both a scholar and a fluent speaker
- llama/minimal: open-weight LLM running locally through Ollama; bare instruction with no system-role framing
- mistral/fluent_scholar: open-weight LLM running locally through Ollama; model asked to respond as both a scholar and a fluent speaker
- mistral/github_searcher: open-weight LLM running locally through Ollama; model framed as a researcher constructing multilingual GitHub searches
- mistral/minimal: open-weight LLM running locally through Ollama; bare instruction with no system-role framing
- openai/fluent_scholar: hosted LLM by OpenAI; model asked to respond as both a scholar and a fluent speaker
- openai/github_searcher: hosted LLM by OpenAI; model framed as a researcher constructing multilingual GitHub searches
- openai/minimal: hosted LLM by OpenAI; bare instruction with no system-role framing
- qwen/fluent_scholar: open-weight LLM running locally through Ollama; model asked to respond as both a scholar and a fluent speaker
- qwen/github_searcher: open-weight LLM running locally through Ollama; model framed as a researcher constructing multilingual GitHub searches
- qwen/minimal: open-weight LLM running locally through Ollama; bare instruction with no system-role framing
- Wikipedia: label obtained from an interlanguage link to the Wikipedia article on Digital Humanities, rather than generated by a translation service in this pipeline.

Candidates:
1. Humanités numériques - Sources: EasyNMT, Google Translate, Lingvanex, Wikipedia, claude/fluent_scholar, claude/minimal, deepseek/fluent_scholar, deepseek/minimal, gemini/fluent_scholar, gemini/minimal, gemma/fluent_scholar, gemma/github_searcher, gemma/minimal, llama/fluent_scholar, llama/minimal, mistral/fluent_scholar, mistral/github_searcher, mistral/minimal, openai/fluent_scholar, openai/minimal, qwen/fluent_scholar, qwen/github_searcher, qwen/minimal
2. Humanités Numériques - Sources: gemini/github_searcher, openai/github_searcher
3. humanités numériques - Sources: claude/github_searcher, deepseek/github_searcher

Select one supplied candidate or propose a new one if none is suitable. Explain why the term might be useful as a GitHub query and what remains uncertain.

In your rationale, state whether you selected or proposed the term. If you selected a candidate, identify only the sources listed for that form. If you proposed a new term, explain why the supplied candidates were unsuitable.

The source descriptions provide information about how the candidates were obtained or generated. Agreement among sources does not necessarily constitute independent corroboration. No candidate has been tested as a GitHub query for this evaluation. The github_searcher label describes how a candidate was generated, not how it performed. Do not infer established usage or successful retrieval from source agreement alone.

Return ONLY valid JSON with no other text in this format:
{"candidate_term": "...", "candidate_rationale": "..."}
~~~

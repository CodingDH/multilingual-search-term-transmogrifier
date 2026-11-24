"""Matched candidate-generation and definition prompts for the experiment."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

PROMPT_ROLES = (
    "minimal",
    "fluent_speaker",
    "scholar",
    "fluent_scholar",
    "github_searcher",
)
TASK_TYPES = ("candidate_generation", "definition")

SOURCE_DESCRIPTIONS = {
    "claude": "hosted LLM by Anthropic",
    "openai": "hosted LLM by OpenAI",
    "gemini": "hosted LLM by Google",
    "deepseek": "hosted LLM by DeepSeek",
    "llama": "open-weight LLM running locally through Ollama",
    "gemma": "open-weight LLM running locally through Ollama",
    "qwen": "open-weight LLM running locally through Ollama",
    "mistral": "open-weight LLM running locally through Ollama",
    "Google Translate": "automated machine translation by Google",
    "EasyNMT": "neural machine translation using Helsinki-NLP models",
    "Lingvanex": "automated machine translation by Lingvanex",
    "Wikipedia": (
        "community-curated term from Wikipedia interlanguage links "
        "(human editorial consensus, not machine translation)"
    ),
}

PROMPT_ROLE_DESCRIPTIONS = {
    "minimal": "bare instruction with no system-role framing",
    "fluent_speaker": "model asked to respond as a fluent speaker",
    "scholar": "model asked to respond as a scholar of the source concept",
    "fluent_scholar": (
        "model asked to respond as both a scholar and a fluent speaker"
    ),
    "github_searcher": (
        "model framed as a researcher constructing multilingual GitHub searches"
    ),
}


@dataclass(frozen=True)
class PromptPair:
    """One versioned system/user prompt pair rendered for an experimental cell."""

    prompt_id: str
    prompt_version: str
    system_prompt: str | None
    user_prompt: str


def _system_prompt(
    task_type: str,
    role: str,
    source_concept: str,
    language_name: str,
) -> str | None:
    """Return the system role for one task, authority condition, and language."""
    if role == "minimal":
        return None
    if role == "fluent_speaker":
        return f"You are a fluent {language_name} speaker."
    if role == "scholar":
        return f"You are a {source_concept} scholar."
    if role == "fluent_scholar":
        return f"You are a {source_concept} scholar and a fluent {language_name} speaker."
    if role == "github_searcher":
        if task_type == "candidate_generation":
            return (
                f"You are a researcher studying {source_concept} coding communities "
                f"on GitHub. Because GitHub is a global platform, you need to "
                f"translate {source_concept} into {language_name} for use as a search "
                "query to identify relevant activity across repositories, users, "
                "issues, and topics."
            )
        return (
            f"You are a researcher studying {source_concept} coding communities "
            f"on GitHub. Because GitHub is a global platform, you need to define "
            f"{source_concept} in {language_name} for the purpose of identifying "
            "relevant activity across repositories, users, issues, and topics."
        )
    raise ValueError(f"Unsupported prompt role: {role}")


def _candidate_user_prompt(
    role: str,
    source_concept: str,
    language_name: str,
    language_code: str,
) -> str:
    """Return one standardized candidate request under the selected system role."""
    schema = '{"candidate_term": "...", "candidate_rationale": "..."}'
    if role in {"fluent_speaker", "fluent_scholar"}:
        return (
            f"Translate '{source_concept}' into {language_name} "
            f"(ISO {language_code}). Provide your translation and rationale in "
            f"{language_name}. Return ONLY valid JSON with no other "
            f"text: {schema}"
        )
    if role in {"minimal", "scholar", "github_searcher"}:
        return (
            f"Translate '{source_concept}' into {language_name} (ISO {language_code}). "
            f"Provide your translation and rationale. Return ONLY valid JSON with no "
            f"other text: "
            f"{schema}"
        )
    raise ValueError(f"Unsupported prompt role: {role}")


def _definition_user_prompt(
    role: str,
    source_concept: str,
    language_name: str,
    language_code: str,
) -> str:
    """Return the definition counterpart to one generation prompt role."""
    schema = '{"definition": "...", "definition_rationale": "..."}'
    if role in {"fluent_speaker", "fluent_scholar"}:
        return (
            f"Define '{source_concept}' in {language_name} "
            f"(ISO {language_code}). Provide your definition and rationale in "
            f"{language_name}. Return ONLY valid JSON with no other "
            f"text: {schema}"
        )
    if role in {"minimal", "scholar", "github_searcher"}:
        return (
            f"Define '{source_concept}' in {language_name} (ISO {language_code}). "
            f"Provide your definition and rationale. Return ONLY valid JSON with no "
            f"other text: {schema}"
        )
    raise ValueError(f"Unsupported prompt role: {role}")


def render_prompt(
    task_type: str,
    role: str,
    source_concept: str,
    language_name: str,
    language_code: str,
) -> PromptPair:
    """Render one immutable prompt pair for candidate generation or definition."""
    if task_type not in TASK_TYPES:
        raise ValueError(f"Unsupported task type: {task_type}")
    if role not in PROMPT_ROLES:
        raise ValueError(f"Unsupported prompt role: {role}")
    if task_type == "candidate_generation":
        return PromptPair(
            prompt_id=f"candidate_{role}_v1",
            prompt_version="1",
            system_prompt=_system_prompt(
                task_type, role, source_concept, language_name
            ),
            user_prompt=_candidate_user_prompt(
                role, source_concept, language_name, language_code
            ),
        )
    return PromptPair(
        prompt_id=f"definition_{role}_v1",
        prompt_version="1",
        system_prompt=_system_prompt(task_type, role, source_concept, language_name),
        user_prompt=_definition_user_prompt(
            role, source_concept, language_name, language_code
        ),
    )


def _format_evidence(evidence: Sequence[Mapping[str, object]], value_key: str) -> str:
    """Render one fixed, ordered evidence list with visible source labels."""
    lines = []
    for position, item in enumerate(evidence, start=1):
        value = str(item[value_key]).strip()
        raw_sources = item.get("sources", [])
        sources = [raw_sources] if isinstance(raw_sources, str) else list(raw_sources)
        source_text = ", ".join(str(source) for source in sources)
        lines.append(f"{position}. {value} - Sources: {source_text}")
    if not lines:
        raise ValueError("Judge evidence cannot be empty")
    return "\n".join(lines)


def _format_source_descriptions(evidence: Sequence[Mapping[str, object]]) -> str:
    """Describe each evidence source using the authority framing under study."""
    source_labels = {
        str(source)
        for item in evidence
        for source in (
            [item.get("sources")]
            if isinstance(item.get("sources"), str)
            else item.get("sources", [])
        )
    }
    descriptions = []
    for source in sorted(source_labels, key=str.casefold):
        if "/" in source:
            service, role = source.split("/", 1)
            service_description = SOURCE_DESCRIPTIONS.get(service, "LLM source")
            role_description = PROMPT_ROLE_DESCRIPTIONS.get(
                role, "experimental prompt condition"
            )
            description = f"{service_description}; {role_description}"
        else:
            description = SOURCE_DESCRIPTIONS.get(source, "reference source")
        descriptions.append(f"- {source}: {description}")
    return "\n".join(descriptions)


def render_judge_prompt(
    judge_task: str,
    source_concept: str,
    language_name: str,
    language_code: str,
    evidence: Sequence[Mapping[str, object]],
    include_source_descriptions: bool = False,
) -> PromptPair:
    """Render a translation or definition judge prompt from fixed evidence."""
    base = (
        f"You are a researcher studying {source_concept} coding communities on "
        f"GitHub. Because GitHub is a global platform, you need to evaluate "
    )
    authority_context = ""
    if include_source_descriptions:
        authority_context = (
            "Source descriptions:\n"
            f"{_format_source_descriptions(evidence)}\n\n"
        )
    if judge_task == "translation":
        system_prompt = (
            base
            + f"potential translations of {source_concept} into {language_name} for "
            "use as a search query to identify relevant activity across repositories, "
            "users, issues, and topics."
        )
        evidence_text = _format_evidence(evidence, "candidate_term")
        user_prompt = (
            f"Here is a series of potential translations of '{source_concept}' into "
            f"{language_name} (ISO {language_code}).\n\n{authority_context}"
            f"{evidence_text}\n\n"
            "Select one of these translations or propose a new translation if none "
            "is suitable. Provide your translation and rationale. "
            "Return ONLY valid JSON with no other text: "
            '{"candidate_term": "...", "candidate_rationale": "..."}'
        )
    elif judge_task == "definition":
        system_prompt = (
            base
            + f"potential definitions of {source_concept} in {language_name} for "
            "determining what constitutes relevant activity across repositories, "
            "users, issues, and topics."
        )
        evidence_text = _format_evidence(evidence, "definition")
        user_prompt = (
            f"Here is a series of potential definitions of '{source_concept}' in "
            f"{language_name} (ISO {language_code}).\n\n{authority_context}"
            f"{evidence_text}\n\n"
            "Select one of these definitions or propose a new definition if none is "
            "suitable. Provide your definition and rationale. "
            "Return ONLY valid JSON with no other text: "
            '{"definition": "...", "definition_rationale": "..."}'
        )
    else:
        raise ValueError(f"Unsupported judge task: {judge_task}")
    return PromptPair(
        prompt_id=(
            f"judge_{judge_task}_source_descriptions_v1"
            if include_source_descriptions
            else f"judge_{judge_task}_v2"
        ),
        prompt_version="1" if include_source_descriptions else "2",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
    )

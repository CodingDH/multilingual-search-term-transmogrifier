"""Hosted-model execution using the experiment's shared observation contract."""

from __future__ import annotations

import math
import time
from importlib.metadata import version
from typing import Mapping

import apikey
from anthropic import Anthropic
from google import genai as google_genai
from google.genai import types as google_types
from openai import OpenAI
from pydantic import ValidationError

from scripts.candidate_generation.response_parsing import parse_model_response
from scripts.experiments.dh_definitional_variability.ollama_client import utc_now
from scripts.experiments.dh_definitional_variability.schemas import OBSERVATION_COLUMNS


def _optional(value: object) -> object | None:
    """Convert pandas missing values to ordinary Python None."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    return value


class HostedClients:
    """Lazily construct only the API clients requested by an execution plan."""

    def __init__(self) -> None:
        self._clients: dict[str, object] = {}

    def get(self, provider: str):
        """Return a cached client after loading that provider's credentials."""
        if provider in self._clients:
            return self._clients[provider]
        if provider == "openai":
            client = OpenAI(
                api_key=apikey.load("CODING_DH_OPENAI_KEY"),
                project=apikey.load("CODING_DH_OPENAI_PROJECT_ID"),
                organization=apikey.load("CODING_DH_OPENAI_ORGANIZATION_ID"),
            )
        elif provider == "deepseek":
            client = OpenAI(
                api_key=apikey.load("CODING_DH_DEEPSEEK_KEY"),
                base_url="https://api.deepseek.com",
            )
        elif provider == "anthropic":
            client = Anthropic(api_key=apikey.load("CODING_DH_CLAUDE_KEY"))
        elif provider == "gemini":
            client = google_genai.Client(api_key=apikey.load("CODING_DH_GEMINI_KEY"))
        else:
            raise ValueError(f"Unsupported hosted provider: {provider}")
        self._clients[provider] = client
        return client


def _messages(row: Mapping[str, object]) -> list[dict[str, str]]:
    """Build OpenAI-compatible messages while omitting an absent system role."""
    messages = []
    system_prompt = _optional(row.get("system_prompt"))
    if system_prompt:
        messages.append({"role": "system", "content": str(system_prompt)})
    messages.append({"role": "user", "content": str(row["user_prompt"])})
    return messages


def _base_observation(
    row: Mapping[str, object], attempt_index: int, repository_commit: str | None
) -> dict[str, object]:
    """Create an empty append-ready observation carrying planned provenance."""
    observation = {column: None for column in OBSERVATION_COLUMNS}
    observation.update({key: _optional(value) for key, value in row.items()})
    observation.update(
        {
            "attempt_index": attempt_index,
            "repository_commit": repository_commit,
            "started_at_utc": utc_now(),
        }
    )
    return observation


def _openai_compatible(row, client, provider: str) -> dict[str, object]:
    """Call OpenAI or DeepSeek and return provider-neutral response metadata."""
    response = client.chat.completions.create(
        model=str(row["model_requested_tag"]),
        messages=_messages(row),
        temperature=_optional(row.get("generation_temperature")),
        top_p=_optional(row.get("generation_top_p")),
        max_tokens=int(row["generation_max_output_tokens"]),
    )
    choice = response.choices[0]
    usage = response.usage
    return {
        "raw_response": choice.message.content or "",
        "model_identifier_returned": response.model,
        "provider_request_id": response.id,
        "provider_finish_reason": choice.finish_reason,
        "provider_input_token_count": getattr(usage, "prompt_tokens", None),
        "provider_output_token_count": getattr(usage, "completion_tokens", None),
        "provider_total_token_count": getattr(usage, "total_tokens", None),
        "provider_client_version": version("openai"),
        "provider": provider,
    }


def _anthropic(row, client) -> dict[str, object]:
    """Call Anthropic while keeping its system prompt outside message history."""
    kwargs = {
        "model": str(row["model_requested_tag"]),
        "max_tokens": int(row["generation_max_output_tokens"]),
        "messages": [{"role": "user", "content": str(row["user_prompt"])}],
        "temperature": _optional(row.get("generation_temperature")),
    }
    system_prompt = _optional(row.get("system_prompt"))
    if system_prompt:
        kwargs["system"] = str(system_prompt)
    response = client.messages.create(**kwargs)
    return {
        "raw_response": "".join(
            block.text for block in response.content if getattr(block, "type", None) == "text"
        ),
        "model_identifier_returned": response.model,
        "provider_request_id": response.id,
        "provider_finish_reason": response.stop_reason,
        "provider_input_token_count": response.usage.input_tokens,
        "provider_output_token_count": response.usage.output_tokens,
        "provider_total_token_count": response.usage.input_tokens + response.usage.output_tokens,
        "provider_client_version": version("anthropic"),
        "provider": "anthropic",
    }


def _gemini(row, client) -> dict[str, object]:
    """Call Gemini using its native generation configuration."""
    is_judge = str(row["task_type"]) in {"translation_judge", "definition_judge"}
    config_kwargs = {
        "temperature": _optional(row.get("generation_temperature")),
        "top_p": _optional(row.get("generation_top_p")),
        "max_output_tokens": int(row["generation_max_output_tokens"]),
    }
    reasoning_config = "provider_default"
    if is_judge:
        # Gemini 2.5 Flash otherwise spends most of a 2,048-token judge budget
        # on hidden thinking and can truncate the visible JSON near 80 tokens.
        config_kwargs["thinking_config"] = google_types.ThinkingConfig(
            thinking_budget=0
        )
        reasoning_config = "thinking_budget=0"
    system_prompt = _optional(row.get("system_prompt"))
    if system_prompt:
        config_kwargs["system_instruction"] = str(system_prompt)
    response = client.models.generate_content(
        model=str(row["model_requested_tag"]),
        contents=str(row["user_prompt"]),
        config=google_types.GenerateContentConfig(**config_kwargs),
    )
    usage = response.usage_metadata
    candidate = response.candidates[0] if response.candidates else None
    finish_reason = getattr(candidate, "finish_reason", None)
    return {
        "raw_response": response.text or "",
        "model_identifier_returned": str(row["model_requested_tag"]),
        "provider_finish_reason": getattr(finish_reason, "name", finish_reason),
        "provider_input_token_count": getattr(usage, "prompt_token_count", None),
        "provider_output_token_count": getattr(usage, "candidates_token_count", None),
        "provider_total_token_count": getattr(usage, "total_token_count", None),
        "provider_client_version": version("google-genai"),
        "provider": "gemini",
        "provider_reasoning_config": reasoning_config,
    }


def execute_hosted_observation(
    planned_row: Mapping[str, object],
    *,
    provider: str,
    clients: HostedClients,
    attempt_index: int,
    repository_commit: str | None,
) -> dict[str, object]:
    """Execute one hosted request and parse it with the shared Pydantic schemas."""
    observation = _base_observation(planned_row, attempt_index, repository_commit)
    started = time.perf_counter()
    try:
        client = clients.get(provider)
        if provider in {"openai", "deepseek"}:
            response = _openai_compatible(planned_row, client, provider)
        elif provider == "anthropic":
            response = _anthropic(planned_row, client)
        elif provider == "gemini":
            response = _gemini(planned_row, client)
        else:
            raise ValueError(f"Unsupported hosted provider: {provider}")
        parsed = parse_model_response(response["raw_response"], str(planned_row["task_type"]))
        observation.update(response)
        observation.update(
            {
                "completed_at_utc": utc_now(),
                "provider_request_duration_seconds": time.perf_counter() - started,
                "parse_status": parsed.parse_status,
                "parse_error": parsed.parse_error,
                "candidate_term": parsed.candidate_term,
                "candidate_rationale": parsed.candidate_rationale,
                "definition": parsed.definition,
                "definition_rationale": parsed.definition_rationale,
                "status": "parse_failure" if parsed.parse_status == "parse_failure" else "success",
            }
        )
    except ValidationError:
        raise
    except Exception as error:
        observation.update(
            {
                "completed_at_utc": utc_now(),
                "provider": provider,
                "provider_request_duration_seconds": time.perf_counter() - started,
                "status": "request_error",
                "error_type": type(error).__name__,
                "error_message": str(error),
            }
        )
    return observation

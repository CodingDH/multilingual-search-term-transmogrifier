"""Task-neutral Ollama execution for the definitional-variability experiment."""

from __future__ import annotations

import math
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping

import ollama
from pydantic import ValidationError

from scripts.candidate_generation.response_parsing import parse_model_response
from scripts.experiments.dh_definitional_variability.schemas import OBSERVATION_COLUMNS


def utc_now() -> str:
    """Return a compact UTC timestamp for one request boundary."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def ollama_version() -> str | None:
    """Return the installed Ollama command version when available."""
    try:
        result = subprocess.run(
            ["ollama", "--version"],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (FileNotFoundError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() or result.stderr.strip() or None


def repository_commit(project_root: str | Path) -> str | None:
    """Return the current repository commit without modifying the worktree."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=project_root,
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except subprocess.SubprocessError:
        return None
    return result.stdout.strip() or None


def _value(item, *names):
    """Read the first available field from an Ollama object or mapping."""
    for name in names:
        if isinstance(item, Mapping) and name in item:
            return item[name]
        value = getattr(item, name, None)
        if value is not None:
            return value
    return None


def installed_model_digests(client: ollama.Client) -> dict[str, str | None]:
    """Return installed model tags mapped to their immutable manifest digests."""
    try:
        response = client.list()
    except ConnectionError as error:
        raise RuntimeError(
            "Could not connect to Ollama. Start the Ollama application or run "
            "`ollama serve`, then retry the same batch."
        ) from error
    models = _value(response, "models") or []
    return {
        str(_value(model, "model", "name")): _value(model, "digest")
        for model in models
        if _value(model, "model", "name")
    }


def _safe_text(value: object) -> str:
    """Preserve lone Unicode surrogates as reversible escape sequences."""
    text = "" if value is None else str(value)
    return "".join(
        f"\\u{ord(character):04x}"
        if 0xD800 <= ord(character) <= 0xDFFF
        else character
        for character in text
    )


def _optional_value(value: object) -> object | None:
    """Convert pandas-style missing scalars back to ordinary Python None."""
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    return value


def execute_ollama_observation(
    planned_row: Mapping[str, object],
    *,
    client: ollama.Client,
    attempt_index: int,
    model_digest: str | None,
    installed_ollama_version: str | None,
    commit: str | None,
) -> dict[str, object]:
    """Execute one planned prompt and return a complete append-ready observation."""
    observation = {column: None for column in OBSERVATION_COLUMNS}
    observation.update(
        {key: _optional_value(value) for key, value in planned_row.items()}
    )
    observation.update(
        {
            "attempt_index": attempt_index,
            "model_digest": model_digest,
            "ollama_version": installed_ollama_version,
            "repository_commit": commit,
            "provider": "ollama",
            "provider_client_version": installed_ollama_version,
            "started_at_utc": utc_now(),
        }
    )
    messages = []
    system_prompt = _optional_value(planned_row.get("system_prompt"))
    if system_prompt:
        messages.append({"role": "system", "content": str(system_prompt)})
    messages.append({"role": "user", "content": planned_row["user_prompt"]})
    options = {
        "temperature": _optional_value(planned_row.get("generation_temperature")),
        "top_p": _optional_value(planned_row.get("generation_top_p")),
        "top_k": _optional_value(planned_row.get("generation_top_k")),
        "num_predict": _optional_value(
            planned_row.get("generation_max_output_tokens")
        ),
        "seed": _optional_value(planned_row.get("seed_requested")),
    }
    options = {key: value for key, value in options.items() if value is not None}
    try:
        response = client.chat(
            model=str(planned_row["model_requested_tag"]),
            messages=messages,
            options=options,
        )
        raw_response = _safe_text(_value(_value(response, "message"), "content"))
        parsed = parse_model_response(raw_response, str(planned_row["task_type"]))
        done = _value(response, "done")
        prompt_tokens = _value(response, "prompt_eval_count")
        output_tokens = _value(response, "eval_count")
        total_tokens = (
            prompt_tokens + output_tokens
            if prompt_tokens is not None and output_tokens is not None
            else None
        )
        total_duration = _value(response, "total_duration")
        observation.update(
            {
                "completed_at_utc": utc_now(),
                "model_identifier_returned": _value(response, "model"),
                "raw_response": raw_response,
                "parse_status": parsed.parse_status,
                "parse_error": parsed.parse_error,
                "candidate_term": parsed.candidate_term,
                "candidate_rationale": parsed.candidate_rationale,
                "definition": parsed.definition,
                "definition_rationale": parsed.definition_rationale,
                "ollama_done": done,
                "ollama_done_reason": _value(response, "done_reason"),
                "ollama_total_duration": total_duration,
                "ollama_load_duration": _value(response, "load_duration"),
                "ollama_prompt_eval_count": _value(response, "prompt_eval_count"),
                "ollama_prompt_eval_duration": _value(response, "prompt_eval_duration"),
                "ollama_eval_count": _value(response, "eval_count"),
                "ollama_eval_duration": _value(response, "eval_duration"),
                "provider_finish_reason": _value(response, "done_reason"),
                "provider_input_token_count": prompt_tokens,
                "provider_output_token_count": output_tokens,
                "provider_total_token_count": total_tokens,
                "provider_request_duration_seconds": (
                    total_duration / 1_000_000_000
                    if total_duration is not None
                    else None
                ),
            }
        )
        if done is False:
            observation["status"] = "incomplete_response"
            observation["error_type"] = "OllamaIncompleteResponse"
            observation["error_message"] = "Ollama returned done=False"
        elif parsed.parse_status == "parse_failure":
            observation["status"] = "parse_failure"
        else:
            observation["status"] = "success"
    except ValidationError:
        # A client-side schema failure means our request construction or the
        # installed client contract is wrong. It is not a model observation.
        raise
    except Exception as error:
        observation.update(
            {
                "completed_at_utc": utc_now(),
                "status": "request_error",
                "error_type": type(error).__name__,
                "error_message": str(error),
            }
        )
    return observation

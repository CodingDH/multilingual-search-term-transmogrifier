"""Strictly validate LLM JSON and visibly distinguish salvaged responses."""

from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass
from typing import Literal

from pydantic import ValidationError

from scripts.candidate_generation.response_schemas import (
    CandidateResponse,
    DefinitionResponse,
)

ParseStatus = Literal["strict_parse_success", "salvaged_parse_success", "parse_failure"]


@dataclass(frozen=True)
class ParsedModelResponse:
    """Represent parsed values while preserving how reliably they were recovered."""

    parse_status: ParseStatus
    candidate_term: str | None = None
    candidate_rationale: str | None = None
    definition: str | None = None
    definition_rationale: str | None = None
    parse_error: str | None = None


def _response_model(task_type: str):
    """Return the schema associated with an independent or judge task."""
    if task_type in {"candidate_generation", "translation_judge"}:
        return CandidateResponse
    if task_type in {"definition", "definition_judge"}:
        return DefinitionResponse
    raise ValueError(f"Unsupported task type: {task_type}")


def _first_object(text: str) -> str | None:
    """Extract the first balanced JSON-like object without executing model text."""
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    in_string = False
    escaped = False
    quote = ""
    for index in range(start, len(text)):
        character = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == quote:
                in_string = False
            continue
        if character in {'"', "'"}:
            in_string = True
            quote = character
        elif character == "{":
            depth += 1
        elif character == "}":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    return None


def _load_salvage_object(raw_response: str) -> dict:
    """Recover a dictionary from fences, surrounding prose, or Python-style quotes."""
    cleaned = re.sub(
        r"^\s*```(?:json)?\s*", "", raw_response.strip(), flags=re.IGNORECASE
    )
    cleaned = re.sub(r"\s*```\s*$", "", cleaned)
    object_text = _first_object(cleaned)
    if object_text is None:
        raise ValueError("No complete object was found in the response")
    try:
        loaded = json.loads(object_text)
    except json.JSONDecodeError:
        loaded = ast.literal_eval(object_text)
    if not isinstance(loaded, dict):
        raise ValueError("Recovered response is not an object")
    return loaded


def _canonicalize(data: dict, task_type: str) -> dict:
    """Map common near-miss keys without presenting recovery as strict compliance."""
    aliases = {
        "candidate_term": (
            "translated_term",
            "translated_target",
            "translation",
            "translated_text",
            "translated_word",
            "term",
        ),
        "candidate_rationale": (
            "translation_rationale",
            "rationale",
            "reason",
            "explanation",
            "translation_reason",
            "translation_explanation",
        ),
        "definition": ("definition_text", "field_definition"),
        "definition_rationale": (
            "rationale",
            "reason",
            "explanation",
        ),
    }
    required = (
        ("candidate_term", "candidate_rationale")
        if task_type in {"candidate_generation", "translation_judge"}
        else ("definition", "definition_rationale")
    )
    canonical = {}
    for field in required:
        if field in data:
            canonical[field] = data[field]
            continue
        for alias in aliases[field]:
            if alias in data:
                canonical[field] = data[alias]
                break
    return canonical


def _to_result(model_response, parse_status: ParseStatus) -> ParsedModelResponse:
    """Convert a validated Pydantic response into the common parsing result."""
    values = model_response.model_dump()
    return ParsedModelResponse(parse_status=parse_status, **values)


def parse_model_response(raw_response: str | None, task_type: str) -> ParsedModelResponse:
    """Apply exact JSON validation first, then a visibly flagged recovery pass."""
    model = _response_model(task_type)
    if not isinstance(raw_response, str) or not raw_response.strip():
        return ParsedModelResponse(parse_status="parse_failure", parse_error="Model response contained no text")
    try:
        return _to_result(
            model.model_validate_json(raw_response.strip()), "strict_parse_success"
        )
    except (ValidationError, ValueError, json.JSONDecodeError) as strict_error:
        try:
            recovered = _canonicalize(_load_salvage_object(raw_response), task_type)
            return _to_result(
                model.model_validate(recovered), "salvaged_parse_success"
            )
        except (ValidationError, ValueError, SyntaxError) as salvage_error:
            return ParsedModelResponse(
                parse_status="parse_failure",
                parse_error=(
                    f"Strict validation: {strict_error}; "
                    f"salvage validation: {salvage_error}"
                ),
            )

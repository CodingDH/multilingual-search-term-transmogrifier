"""Column contracts for definitional-variability experiment output."""

from __future__ import annotations

from collections.abc import Mapping

PLANNED_OBSERVATION_COLUMNS = (
    "experiment_id",
    "repetition_index",
    "task_type",
    "source_concept",
    "source_label",
    "target_language_code",
    "target_language_name",
    "model_service",
    "model_requested_tag",
    "prompt_role",
    "prompt_id",
    "prompt_version",
    "system_prompt",
    "user_prompt",
    "seed_requested",
    "generation_temperature",
    "generation_top_p",
    "generation_top_k",
    "generation_max_output_tokens",
)

OBSERVATION_COLUMNS = (
    *PLANNED_OBSERVATION_COLUMNS,
    "attempt_index",
    "model_digest",
    "model_identifier_returned",
    "ollama_version",
    "started_at_utc",
    "completed_at_utc",
    "status",
    "parse_status",
    "candidate_term",
    "candidate_rationale",
    "definition",
    "definition_rationale",
    "raw_response",
    "parse_error",
    "error_type",
    "error_message",
    "ollama_done",
    "ollama_done_reason",
    "ollama_total_duration",
    "ollama_load_duration",
    "ollama_prompt_eval_count",
    "ollama_prompt_eval_duration",
    "ollama_eval_count",
    "ollama_eval_duration",
    "repository_commit",
    "provider",
    "provider_reasoning_config",
    "provider_request_id",
    "provider_finish_reason",
    "provider_input_token_count",
    "provider_output_token_count",
    "provider_total_token_count",
    "provider_request_duration_seconds",
    "provider_client_version",
)

JUDGE_EVIDENCE_COLUMNS = (
    "experiment_id",
    "service",
    "repetition_index",
    "judge_task",
    "language_code",
    "language_name",
    "evidence_position",
    "evidence_value",
    "evidence_source",
)


def validate_columns(row: Mapping[str, object], columns: tuple[str, ...]) -> None:
    """Raise when an experimental observation omits required contract fields."""
    missing = [column for column in columns if column not in row]
    if missing:
        raise ValueError(f"Missing required fields: {', '.join(missing)}")

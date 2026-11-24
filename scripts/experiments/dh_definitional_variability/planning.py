"""Build deterministic experimental rows without making model calls."""

from __future__ import annotations

import itertools
import json
from pathlib import Path

import pandas as pd

from scripts.experiments.dh_definitional_variability.model_specs import MODEL_SPECS
from scripts.experiments.dh_definitional_variability.prompts import render_prompt
from scripts.experiments.dh_definitional_variability.schemas import (
    PLANNED_OBSERVATION_COLUMNS,
)


def load_config(path: str | Path) -> dict:
    """Load and minimally validate the experiment's JSON configuration."""
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    required = {
        "experiment_id",
        "source_concept",
        "languages",
        "models",
        "tasks",
        "prompt_roles",
        "translation_judge_fixed_sources",
        "repetitions",
        "generation_settings",
    }
    missing = sorted(required - set(config))
    if missing:
        raise ValueError(f"Configuration is missing: {', '.join(missing)}")
    return config


def build_plan(
    config: dict,
    *,
    repetitions: int | None = None,
    models: list[str] | None = None,
) -> pd.DataFrame:
    """Return one row per task-language-model-role-repetition condition."""
    selected_models = models or list(config["models"])
    unknown = sorted(set(selected_models) - set(MODEL_SPECS))
    if unknown:
        raise ValueError(f"Unknown local model keys: {', '.join(unknown)}")
    repetition_count = repetitions or int(config["repetitions"])
    if repetition_count < 1:
        raise ValueError("repetitions must be at least 1")
    settings = config["generation_settings"]
    rows = []
    dimensions = itertools.product(
        config["tasks"],
        config["languages"],
        selected_models,
        config["prompt_roles"],
        range(1, repetition_count + 1),
    )
    for task_type, language, model_service, prompt_role, repetition_index in dimensions:
        prompt = render_prompt(
            task_type=task_type,
            role=prompt_role,
            source_concept=config["source_concept"],
            language_name=language["name"],
            language_code=language["code"],
        )
        rows.append(
            {
                "experiment_id": config["experiment_id"],
                "repetition_index": repetition_index,
                "task_type": task_type,
                "source_concept": config["source_concept"],
                "source_label": config["source_concept"],
                "target_language_code": language["code"],
                "target_language_name": language["name"],
                "model_service": model_service,
                "model_requested_tag": MODEL_SPECS[model_service]["model"],
                "prompt_role": prompt_role,
                "prompt_id": prompt.prompt_id,
                "prompt_version": prompt.prompt_version,
                "system_prompt": prompt.system_prompt,
                "user_prompt": prompt.user_prompt,
                "seed_requested": settings.get("seed"),
                "generation_temperature": settings.get("temperature"),
                "generation_top_p": settings.get("top_p"),
                "generation_top_k": settings.get("top_k"),
                "generation_max_output_tokens": settings.get("num_predict"),
            }
        )
    plan = pd.DataFrame(rows, columns=PLANNED_OBSERVATION_COLUMNS)
    identity_columns = [
        "experiment_id",
        "task_type",
        "target_language_code",
        "model_service",
        "prompt_role",
        "repetition_index",
    ]
    if plan.duplicated(identity_columns).any():
        raise ValueError("Planned experimental rows are not unique")
    return plan

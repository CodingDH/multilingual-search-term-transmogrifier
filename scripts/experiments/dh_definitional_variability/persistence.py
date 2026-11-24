"""Persist experimental plans and responses outside canonical candidate data."""

from __future__ import annotations

import csv
from collections.abc import Mapping
from pathlib import Path

import pandas as pd

from scripts.experiments.dh_definitional_variability.schemas import (
    JUDGE_EVIDENCE_COLUMNS,
    OBSERVATION_COLUMNS,
    validate_columns,
)

CONDITION_COLUMNS = (
    "experiment_id",
    "task_type",
    "target_language_code",
    "model_service",
    "prompt_role",
    "repetition_index",
)


def datasets_directory(experiment_directory: str | Path) -> Path:
    """Return and create the experiment's isolated datasets directory."""
    directory = Path(experiment_directory) / "datasets"
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def model_output_path(
    experiment_directory: str | Path, service: str, prompt_role: str
) -> Path:
    """Return the stable service-and-prompt output file for the experiment."""
    directory = datasets_directory(experiment_directory) / "model_outputs"
    directory.mkdir(parents=True, exist_ok=True)
    return directory / f"{service}_{prompt_role}.csv"


def judge_evidence_path(
    experiment_directory: str | Path,
    condition: str = "source_labels",
) -> Path:
    """Return the ordered evidence table for one versioned judge condition."""
    filename = (
        "judge_evidence.csv"
        if condition == "source_labels"
        else f"judge_evidence_{condition}.csv"
    )
    return datasets_directory(experiment_directory) / filename


def append_observation(row: Mapping[str, object], output_path: str | Path) -> None:
    """Append one complete attempt immediately using the fixed observation schema."""
    validate_columns(row, OBSERVATION_COLUMNS)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    write_header = not output.exists() or output.stat().st_size == 0
    with output.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=OBSERVATION_COLUMNS,
            extrasaction="raise",
            quoting=csv.QUOTE_ALL,
        )
        if write_header:
            writer.writeheader()
        writer.writerow({column: row.get(column) for column in OBSERVATION_COLUMNS})
        handle.flush()


def append_judge_evidence(row: Mapping[str, object], output_path: str | Path) -> None:
    """Append one ordered item shown to a translation or definition judge."""
    validate_columns(row, JUDGE_EVIDENCE_COLUMNS)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    write_header = not output.exists() or output.stat().st_size == 0
    with output.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=JUDGE_EVIDENCE_COLUMNS,
            extrasaction="raise",
            quoting=csv.QUOTE_ALL,
        )
        if write_header:
            writer.writeheader()
        writer.writerow({column: row.get(column) for column in JUDGE_EVIDENCE_COLUMNS})
        handle.flush()


def read_observations(output_path: str | Path) -> pd.DataFrame:
    """Read prior attempts, returning an empty contracted table before first write."""
    output = Path(output_path)
    if not output.exists() or output.stat().st_size == 0:
        return pd.DataFrame(columns=OBSERVATION_COLUMNS)
    return pd.read_csv(output)


def successful_conditions(observations: pd.DataFrame) -> set[tuple[object, ...]]:
    """Return natural condition keys with at least one successfully parsed response."""
    if observations.empty:
        return set()
    successful = observations.loc[observations["status"].eq("success")]
    return set(successful.loc[:, CONDITION_COLUMNS].itertuples(index=False, name=None))


def next_attempt_index(
    observations: pd.DataFrame, planned_row: Mapping[str, object]
) -> int:
    """Return the next one-based attempt number for a planned condition."""
    if observations.empty:
        return 1
    mask = pd.Series(True, index=observations.index)
    for column in CONDITION_COLUMNS:
        mask &= observations[column].astype(str).eq(str(planned_row[column]))
    attempts = pd.to_numeric(
        observations.loc[mask, "attempt_index"], errors="coerce"
    ).dropna()
    return 1 if attempts.empty else int(attempts.max()) + 1


def condition_attempts(
    observations: pd.DataFrame, planned_row: Mapping[str, object]
) -> pd.DataFrame:
    """Return prior attempts matching one planned experimental condition."""
    if observations.empty:
        return observations.copy()
    mask = pd.Series(True, index=observations.index)
    for column in CONDITION_COLUMNS:
        mask &= observations[column].astype(str).eq(str(planned_row[column]))
    return observations.loc[mask].copy()

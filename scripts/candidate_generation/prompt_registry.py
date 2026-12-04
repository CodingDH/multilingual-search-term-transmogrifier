"""Load and validate immutable prompt metadata from the dataset registry."""

from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path


REGISTRY_PATH = Path(__file__).resolve().parents[2] / "datasets" / "metadata_files" / "prompt_registry.csv"
REQUIRED_COLUMNS = {
    "prompt_id", "prompt_variant", "prompt_version", "prompt_status",
    "system_prompt_template", "user_prompt_template",
    "coding_dh_first_used_at_utc", "coding_dh_archived_at_utc", "notes",
}
VALID_STATUSES = {"active", "historical", "experimental"}


@lru_cache(maxsize=1)
def load_prompt_registry() -> tuple[dict[str, str], ...]:
    """Return validated registry rows while preserving the CSV's row order."""
    with REGISTRY_PATH.open(encoding="utf-8", newline="") as registry_file:
        reader = csv.DictReader(registry_file)
        missing = REQUIRED_COLUMNS.difference(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Prompt registry is missing required columns: {sorted(missing)}")
        rows = tuple(dict(row) for row in reader)

    prompt_ids = [row["prompt_id"].strip() for row in rows]
    if not all(prompt_ids):
        raise ValueError("Every prompt registry row requires a prompt_id")
    if len(prompt_ids) != len(set(prompt_ids)):
        raise ValueError("prompt_id values must be unique")

    variant_versions = [
        (row["prompt_variant"].strip(), row["prompt_version"].strip())
        for row in rows
    ]
    if len(variant_versions) != len(set(variant_versions)):
        raise ValueError("Each prompt variant and version pair must be unique")

    invalid_statuses = sorted({
        row["prompt_status"].strip()
        for row in rows
        if row["prompt_status"].strip() not in VALID_STATUSES
    })
    if invalid_statuses:
        raise ValueError(f"Invalid prompt statuses: {invalid_statuses}")
    return rows


def get_prompt_record(prompt_id: str) -> dict[str, str]:
    """Return one immutable prompt record by its short identifier."""
    matches = [row for row in load_prompt_registry() if row["prompt_id"] == prompt_id]
    if not matches:
        raise ValueError(f"Unknown prompt_id: {prompt_id!r}")
    return matches[0]


def get_versioned_prompt_record(
    prompt_variant: str,
    prompt_version: str,
) -> dict[str, str]:
    """Return one registry row by conceptual variant and immutable version."""
    matches = [
        row for row in load_prompt_registry()
        if row["prompt_variant"] == prompt_variant
        and row["prompt_version"] == str(prompt_version)
    ]
    if len(matches) != 1:
        raise ValueError(
            f"Expected one prompt for {prompt_variant!r} version "
            f"{prompt_version!r}; found {len(matches)}"
        )
    return matches[0]


def get_active_prompt_record(prompt_variant: str) -> dict[str, str]:
    """Return the single active registry row for a conceptual prompt variant."""
    matches = [
        row for row in load_prompt_registry()
        if row["prompt_variant"] == prompt_variant and row["prompt_status"] == "active"
    ]
    if len(matches) != 1:
        raise ValueError(
            f"Expected one active prompt for {prompt_variant!r}; found {len(matches)}"
        )
    return matches[0]


def get_prompt_metadata(prompt_variant: str) -> dict[str, str]:
    """Return the active prompt identifier and version for generated rows."""
    record = get_active_prompt_record(prompt_variant)
    return {"prompt_id": record["prompt_id"], "prompt_version": record["prompt_version"]}


def render_prompt_template(template: str, **values: str) -> str:
    """Render known registry placeholders without interpreting JSON braces."""
    rendered = template
    for key, value in values.items():
        rendered = rendered.replace(f"{{{key}}}", str(value))
    return rendered


def record_prompt_first_use(prompt_id: str, observed_at_utc: str) -> None:
    """Atomically record the first successful observation for an unused prompt."""
    rows = [dict(row) for row in load_prompt_registry()]
    matching = [row for row in rows if row["prompt_id"] == prompt_id]
    if not matching:
        raise ValueError(f"Unknown prompt_id: {prompt_id!r}")
    if matching[0]["coding_dh_first_used_at_utc"].strip():
        return
    matching[0]["coding_dh_first_used_at_utc"] = observed_at_utc
    temporary_path = REGISTRY_PATH.with_suffix(".csv.tmp")
    with temporary_path.open("w", encoding="utf-8", newline="") as registry_file:
        writer = csv.DictWriter(registry_file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    temporary_path.replace(REGISTRY_PATH)
    load_prompt_registry.cache_clear()

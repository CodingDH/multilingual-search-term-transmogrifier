#!/usr/bin/env python3
"""Backfill immutable prompt IDs in historical LLM error logs."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
from rich.console import Console

from scripts.candidate_generation.prompt_registry import get_versioned_prompt_record
from scripts.utils import get_data_directory_path


console = Console()


def prompt_id_for_error(row: pd.Series) -> str | None:
    """Resolve known historical prompt provenance without changing direct errors."""
    variant = row.get("variant")
    if not isinstance(variant, str) or not variant.strip():
        return None
    return get_versioned_prompt_record(variant, "1")["prompt_id"]


def main() -> None:
    """Preview or atomically update every prompted historical error file."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-directory", type=Path, help="Override the configured datasets directory")
    parser.add_argument("--apply", action="store_true", help="Write updated error files")
    args = parser.parse_args()
    data_directory = args.data_directory or Path(get_data_directory_path())
    changed_rows = 0
    changed_files = 0
    for path in sorted((data_directory / "error_logs").glob("*_translation_errors.csv")):
        frame = pd.read_csv(path, low_memory=False)
        if "variant" not in frame.columns:
            continue
        if "prompt_id" not in frame.columns:
            frame["prompt_id"] = None
        missing = frame["prompt_id"].isna() | frame["prompt_id"].astype(str).str.strip().eq("")
        for index in frame.index[missing]:
            frame.at[index, "prompt_id"] = prompt_id_for_error(frame.loc[index])
        count = int(frame.loc[missing, "prompt_id"].notna().sum())
        if not count:
            continue
        changed_rows += count
        changed_files += 1
        console.print(f"{path.name}: {count} rows", style="cyan")
        if args.apply:
            temporary_path = path.with_suffix(".csv.tmp")
            frame.to_csv(temporary_path, index=False)
            temporary_path.replace(path)
    action = "Updated" if args.apply else "Would update"
    console.print(f"{action} {changed_rows} rows across {changed_files} files.", style="bold green")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Combine historical service-prompt CSVs into one prompt-ID file per service."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import pandas as pd
from rich.console import Console
from rich.table import Table

from scripts.candidate_generation.translation_versions import (
    infer_service_context,
    load_translation_versions,
    select_service_observation_columns,
)
from scripts.utils import get_data_directory_path


console = Console()


def combine_term_directory(prompt_directory: Path, *, apply: bool) -> list[dict[str, object]]:
    """Combine split historical files for one term and verify observation counts."""
    split_files = []
    for path in sorted(prompt_directory.glob("*_translations.csv")):
        service, variant = infer_service_context(path)
        if variant != "direct":
            split_files.append((service, path))

    results = []
    for service in sorted({service for service, _ in split_files}):
        source_paths = [path for current, path in split_files if current == service]
        frames = [
            load_translation_versions(path, mode="all_history", service=service)
            for path in source_paths
        ]
        combined = pd.concat(frames, ignore_index=True)
        source_rows = len(combined)
        combined = combined.drop_duplicates("transmogrifier_id", keep="first")
        persisted = select_service_observation_columns(combined, service=service)
        output_path = prompt_directory / f"{service}_translations.csv"

        if apply:
            temporary_path = output_path.with_suffix(".csv.tmp")
            persisted.to_csv(temporary_path, index=False, quoting=csv.QUOTE_ALL)
            temporary_path.replace(output_path)

        results.append({
            "term": prompt_directory.parent.name,
            "service": service,
            "source_files": len(source_paths),
            "source_rows": source_rows,
            "unique_rows": len(persisted),
            "output": output_path.name,
        })
    return results


def main() -> None:
    """Preview or create combined service files for one or every candidate term."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--term", help="One term-directory slug; omit with --all-terms")
    parser.add_argument("--all-terms", action="store_true", help="Process every term directory")
    parser.add_argument("--data-directory", type=Path, help="Override the configured datasets directory")
    parser.add_argument("--apply", action="store_true", help="Write combined files atomically")
    args = parser.parse_args()
    if bool(args.term) == bool(args.all_terms):
        parser.error("Choose exactly one of --term or --all-terms")

    data_directory = args.data_directory or Path(get_data_directory_path())
    candidate_root = data_directory / "candidate_terms"
    term_directories = (
        sorted(path for path in candidate_root.iterdir() if path.is_dir())
        if args.all_terms
        else [candidate_root / args.term]
    )
    results = []
    for term_directory in term_directories:
        prompt_directory = term_directory / "prompt_services"
        if prompt_directory.is_dir():
            results.extend(combine_term_directory(prompt_directory, apply=args.apply))

    table = Table(title="Prompt-service file consolidation")
    columns = ("term", "service", "source_files", "source_rows", "unique_rows", "output")
    for column in columns:
        table.add_column(column)
    for result in results:
        table.add_row(*(str(result[column]) for column in columns))
    console.print(table)
    action = "Wrote" if args.apply else "Would write"
    console.print(f"{action} {len(results)} service files.", style="bold green")


if __name__ == "__main__":
    main()

"""Build complete experiment evidence and run translation or definition judges."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
from rich.console import Console
from rich.table import Table

from scripts.candidate_generation.translation_versions import load_translation_versions
from scripts.experiments.dh_definitional_variability.model_specs import MODEL_SPECS
from scripts.experiments.dh_definitional_variability.persistence import (
    datasets_directory,
    judge_evidence_path,
)
from scripts.experiments.dh_definitional_variability.planning import load_config
from scripts.experiments.dh_definitional_variability.prompts import render_judge_prompt
from scripts.experiments.dh_definitional_variability.run_experiment import execute_plan
from scripts.experiments.dh_definitional_variability.schemas import (
    JUDGE_EVIDENCE_COLUMNS,
    PLANNED_OBSERVATION_COLUMNS,
)


console = Console()
TASK_MAP = {
    "candidate_generation": ("translation", "candidate_term", "translation_judge"),
    "definition": ("definition", "definition", "definition_judge"),
}
JUDGE_CONDITIONS = ("source_labels", "source_descriptions")


def load_successful_observations(experiment_dir: Path, experiment_id: str) -> pd.DataFrame:
    """Load successful independent observations across stable model-output files."""
    files = sorted((datasets_directory(experiment_dir) / "model_outputs").glob("*.csv"))
    if not files:
        raise FileNotFoundError("No experiment model outputs are available")
    frame = pd.concat([pd.read_csv(path) for path in files], ignore_index=True)
    return frame[
        frame["experiment_id"].eq(experiment_id)
        & frame["status"].eq("success")
        & frame["task_type"].isin(TASK_MAP)
    ].copy()


def require_complete_independent_matrix(frame: pd.DataFrame, config: dict) -> None:
    """Refuse judge construction until every configured independent cell exists."""
    expected = pd.MultiIndex.from_product(
        [
            config["tasks"],
            [language["code"] for language in config["languages"]],
            config["models"],
            config["prompt_roles"],
            range(1, int(config["repetitions"]) + 1),
        ],
        names=[
            "task_type", "target_language_code", "model_service", "prompt_role",
            "repetition_index",
        ],
    )
    observed = pd.MultiIndex.from_frame(
        frame.reset_index()[list(expected.names)].drop_duplicates()
    )
    missing = expected.difference(observed)
    if len(missing):
        preview = [" / ".join(map(str, values)) for values in missing[:12]]
        raise ValueError(
            f"Judge evidence is incomplete: {len(missing):,} independent conditions "
            f"are missing. First missing conditions: {preview}"
        )


def aggregate_evidence(group: pd.DataFrame, value_column: str) -> list[dict[str, object]]:
    """Deduplicate values while preserving every model and prompt source label."""
    evidence = []
    for value, rows in group.groupby(value_column, sort=False):
        if pd.isna(value) or not str(value).strip():
            continue
        sources = sorted(
            {
                f"{row.model_service}/{row.prompt_role}"
                for row in rows.itertuples(index=False)
            }
        )
        evidence.append({value_column: str(value).strip(), "sources": sources})
    return evidence


def load_fixed_translation_evidence(
    config: dict, project_root: Path
) -> dict[str, list[dict[str, object]]]:
    """Load current direct-service and Wikipedia terms declared in the config."""
    language_codes = {language["code"] for language in config["languages"]}
    evidence_by_language: dict[str, list[dict[str, object]]] = {
        code: [] for code in language_codes
    }
    for source in config["translation_judge_fixed_sources"]:
        path = project_root / source["path"]
        if not path.is_file():
            raise FileNotFoundError(
                f"Configured translation judge source does not exist: {path}"
            )
        frame = load_translation_versions(path, mode="latest")
        required = {"language_code", source["column"]}
        missing = required - set(frame.columns)
        if missing:
            raise ValueError(
                f"{path} is missing configured column(s): {', '.join(sorted(missing))}"
            )
        for row in frame[frame["language_code"].astype(str).isin(language_codes)].itertuples(
            index=False
        ):
            value = getattr(row, source["column"])
            if pd.isna(value) or not str(value).strip():
                continue
            evidence_by_language[str(row.language_code)].append(
                {
                    "candidate_term": str(value).strip(),
                    "sources": [source["label"]],
                }
            )
    return evidence_by_language


def merge_evidence(
    generated: list[dict[str, object]],
    fixed: list[dict[str, object]],
    value_column: str,
) -> list[dict[str, object]]:
    """Merge exact duplicate values and retain every distinct evidence source."""
    merged: dict[str, set[str]] = {}
    for item in [*generated, *fixed]:
        value = str(item[value_column]).strip()
        merged.setdefault(value, set()).update(str(source) for source in item["sources"])
    return [
        {value_column: value, "sources": sorted(sources)}
        for value, sources in sorted(
            merged.items(), key=lambda item: (-len(item[1]), item[0].casefold())
        )
    ]


def build_judge_plan(
    observations: pd.DataFrame,
    config: dict,
    project_root: Path,
    judge_condition: str = "source_labels",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create judge rows and their exact ordered evidence after completeness checks."""
    require_complete_independent_matrix(observations, config)
    settings = config["generation_settings"]
    languages = {language["code"]: language["name"] for language in config["languages"]}
    fixed_translations = load_fixed_translation_evidence(config, project_root)
    plans = []
    evidence_rows = []
    for independent_task, (judge_task, value_column, task_type) in TASK_MAP.items():
        task_rows = observations[observations["task_type"].eq(independent_task)]
        for (language_code, repetition), group in task_rows.groupby(
            ["target_language_code", "repetition_index"]
        ):
            evidence = aggregate_evidence(group, value_column)
            if judge_task == "translation":
                evidence = merge_evidence(
                    evidence,
                    fixed_translations.get(language_code, []),
                    value_column,
                )
            for service in config["models"]:
                prompt = render_judge_prompt(
                    judge_task=judge_task,
                    source_concept=config["source_concept"],
                    language_name=languages[language_code],
                    language_code=language_code,
                    evidence=evidence,
                    include_source_descriptions=(
                        judge_condition == "source_descriptions"
                    ),
                )
                plans.append(
                    {
                        "experiment_id": config["experiment_id"],
                        "repetition_index": repetition,
                        "task_type": task_type,
                        "source_concept": config["source_concept"],
                        "source_label": config["source_concept"],
                        "target_language_code": language_code,
                        "target_language_name": languages[language_code],
                        "model_service": service,
                        "model_requested_tag": MODEL_SPECS[service]["model"],
                        "prompt_role": (
                            "judge"
                            if judge_condition == "source_labels"
                            else "judge_source_descriptions"
                        ),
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
                for position, item in enumerate(evidence, start=1):
                    evidence_rows.append(
                        {
                            "experiment_id": config["experiment_id"],
                            "service": service,
                            "repetition_index": repetition,
                            "judge_task": judge_task,
                            "language_code": language_code,
                            "language_name": languages[language_code],
                            "evidence_position": position,
                            "evidence_value": item[value_column],
                            "evidence_source": "; ".join(item["sources"]),
                        }
                    )
    plan = pd.DataFrame(plans, columns=PLANNED_OBSERVATION_COLUMNS)
    evidence_frame = pd.DataFrame(evidence_rows, columns=JUDGE_EVIDENCE_COLUMNS)
    return plan, evidence_frame


def write_evidence(
    frame: pd.DataFrame,
    experiment_dir: Path,
    judge_condition: str = "source_labels",
) -> Path:
    """Atomically replace reproducible judge evidence derived from complete outputs."""
    output = judge_evidence_path(experiment_dir, judge_condition)
    temporary = output.with_suffix(".csv.tmp")
    frame.to_csv(temporary, index=False)
    temporary.replace(output)
    return output


def summarize(plan: pd.DataFrame, evidence: pd.DataFrame) -> None:
    """Show the compact judge plan before any API or Ollama requests."""
    table = Table(title="Judge plan")
    table.add_column("Judge task")
    table.add_column("Language")
    table.add_column("Rows", justify="right")
    for row in (
        plan.groupby(["task_type", "target_language_code"])
        .size().reset_index(name="rows").itertuples(index=False)
    ):
        table.add_row(row.task_type, row.target_language_code, str(row.rows))
    console.print(table)
    console.print(f"Judge observations: [bold]{len(plan):,}[/bold]")
    console.print(f"Ordered evidence rows: [bold]{len(evidence):,}[/bold]")


def main() -> None:
    """Validate evidence, preview judges, and optionally execute missing rows."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--retry-failures", action="store_true")
    parser.add_argument(
        "--judge-condition",
        choices=JUDGE_CONDITIONS,
        default="source_labels",
        help="Run the existing label-only judge or the authority-description comparison.",
    )
    parser.add_argument("--request-timeout", type=int, default=600)
    parser.add_argument("--yes", action="store_true")
    args = parser.parse_args()

    config_path = Path(args.config).resolve()
    config = load_config(config_path)
    project_root = Path(__file__).resolve().parents[3]
    observations = load_successful_observations(
        config_path.parent, config["experiment_id"]
    )
    try:
        plan, evidence = build_judge_plan(
            observations,
            config,
            project_root,
            judge_condition=args.judge_condition,
        )
    except (FileNotFoundError, ValueError) as error:
        console.print(f"[bold red]{error}[/bold red]")
        sys.exit(1)
    summarize(plan, evidence)
    if not args.execute:
        console.print("Dry run only. Complete independent observations, then add --execute.")
        return
    if not args.yes:
        confirmation = console.input("Type [bold]RUN[/bold] to continue: ")
        if confirmation.strip() != "RUN":
            console.print("Cancelled.")
            return
    evidence_path = write_evidence(
        evidence,
        config_path.parent,
        judge_condition=args.judge_condition,
    )
    console.print(f"Judge evidence written to [bold]{evidence_path}[/bold]")
    execute_plan(
        plan,
        experiment_directory=config_path.parent,
        request_timeout=args.request_timeout,
        retry_failures=args.retry_failures,
        project_root=project_root,
    )


if __name__ == "__main__":
    main()

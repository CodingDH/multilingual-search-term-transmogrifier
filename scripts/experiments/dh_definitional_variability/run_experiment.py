"""Inspect and write definitional-variability experiment plans."""

from __future__ import annotations

import argparse
import signal
import sys
from pathlib import Path

import ollama
import pandas as pd
from pydantic import ValidationError
from rich.console import Console
from rich.table import Table
from tqdm import tqdm

from scripts.experiments.dh_definitional_variability.ollama_client import (
    execute_ollama_observation,
    installed_model_digests,
    ollama_version,
    repository_commit,
)
from scripts.experiments.dh_definitional_variability.hosted_client import (
    HostedClients,
    execute_hosted_observation,
)
from scripts.experiments.dh_definitional_variability.model_specs import model_spec
from scripts.experiments.dh_definitional_variability.planning import build_plan, load_config
from scripts.experiments.dh_definitional_variability.persistence import (
    append_observation,
    condition_attempts,
    model_output_path,
    next_attempt_index,
    read_observations,
)

console = Console()


class StopController:
    """Finish and save the active request after the first interrupt."""

    def __init__(self) -> None:
        self.stop_requested = False
        self._interrupts = 0

    def handle(self, _signum, _frame) -> None:
        """Request a graceful stop once and force interruption on a second signal."""
        self._interrupts += 1
        if self._interrupts == 1:
            self.stop_requested = True
            console.print(
                "\n[bold yellow]SIGINT received. The active request will be saved "
                "before execution stops. Press Ctrl+C again to stop immediately.[/bold yellow]"
            )
            return
        raise KeyboardInterrupt


def summarize_plan(plan) -> None:
    """Print expected rows by task, language, model, and prompt role."""
    table = Table(title="Definitional variability experiment plan")
    table.add_column("Task")
    table.add_column("Language")
    table.add_column("Model")
    table.add_column("Prompt")
    table.add_column("Rows", justify="right")
    grouped = (
        plan.groupby(
            ["task_type", "target_language_code", "model_service", "prompt_role"],
            dropna=False,
        )
        .size()
        .reset_index(name="rows")
    )
    for row in grouped.itertuples(index=False):
        table.add_row(
            row.task_type,
            row.target_language_code,
            row.model_service,
            row.prompt_role,
            str(row.rows),
        )
    console.print(table)
    console.print(f"Total planned rows: [bold]{len(plan):,}[/bold]")


def _assert_digest_consistency(
    observations: pd.DataFrame, experiment_id: str, current_digest: str | None
) -> None:
    """Prevent one experiment from silently mixing immutable local-model artifacts."""
    if observations.empty:
        return
    prior = observations.loc[
        observations["experiment_id"].astype(str).eq(str(experiment_id)), "model_digest"
    ].dropna()
    prior = {str(value) for value in prior if str(value).strip()}
    if prior and prior != {str(current_digest)}:
        raise ValueError(
            f"Experiment {experiment_id} already uses model digest(s) {sorted(prior)}; "
            f"current digest is {current_digest}"
        )


def _normalized_value(value):
    """Normalize empty and numeric CSV values before provenance comparison."""
    if value is None or pd.isna(value):
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return format(float(value), "g")
    return str(value)


def _assert_condition_consistency(
    prior_attempts: pd.DataFrame, planned_row: dict[str, object]
) -> None:
    """Prevent a batch condition from resuming with changed prompts or settings."""
    if prior_attempts.empty:
        return
    provenance_columns = (
        "model_requested_tag",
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
    for column in provenance_columns:
        expected = _normalized_value(planned_row.get(column))
        observed = {
            _normalized_value(value) for value in prior_attempts[column].tolist()
        }
        if observed != {expected}:
            raise ValueError(
                f"Experiment {planned_row['experiment_id']} has prior {column} value(s) "
                f"{sorted(str(value) for value in observed)} for this condition; "
                f"the current value is {expected}. Update the experiment ID only when "
                "the study design itself changes."
            )


def execute_plan(
    plan: pd.DataFrame,
    *,
    experiment_directory: Path,
    request_timeout: int,
    retry_failures: bool,
    project_root: Path,
) -> None:
    """Execute missing local or hosted observations and append every attempt."""
    providers = {
        service: model_spec(service)["provider"]
        for service in plan["model_service"].unique()
    }
    local_plan = plan[plan["model_service"].map(providers).eq("ollama")]
    local_client = None
    digests: dict[str, str | None] = {}
    version = None
    if not local_plan.empty:
        local_client = ollama.Client(timeout=request_timeout)
        digests = installed_model_digests(local_client)
        requested_tags = set(local_plan["model_requested_tag"])
        missing = sorted(requested_tags - set(digests))
        if missing:
            raise RuntimeError(
                f"Required Ollama models are not installed: {', '.join(missing)}"
            )
        version = ollama_version()
    hosted_clients = HostedClients()
    commit = repository_commit(project_root)
    output_cache: dict[Path, pd.DataFrame] = {}
    for row in plan.itertuples(index=False):
        path = model_output_path(
            experiment_directory, row.model_service, row.prompt_role
        )
        if path not in output_cache:
            output_cache[path] = read_observations(path)
            if providers[row.model_service] == "ollama":
                _assert_digest_consistency(
                    output_cache[path],
                    row.experiment_id,
                    digests[row.model_requested_tag],
                )

    stop = StopController()
    previous_handler = signal.signal(signal.SIGINT, stop.handle)
    consecutive_request_errors = 0
    progress = tqdm(total=len(plan), desc="Running model observations", unit="request")
    try:
        for row in plan.to_dict(orient="records"):
            output = model_output_path(
                experiment_directory, row["model_service"], row["prompt_role"]
            )
            prior = condition_attempts(output_cache[output], row)
            _assert_condition_consistency(prior, row)
            if not prior.empty and prior["status"].eq("success").any():
                progress.update(1)
                continue
            if not prior.empty and not retry_failures:
                progress.update(1)
                continue
            attempt_index = next_attempt_index(output_cache[output], row)
            progress.set_postfix(
                model=row["model_service"],
                language=row["target_language_code"],
                task=row["task_type"],
                prompt=row["prompt_role"],
            )
            provider = providers[row["model_service"]]
            if provider == "ollama":
                observation = execute_ollama_observation(
                    row,
                    client=local_client,
                    attempt_index=attempt_index,
                    model_digest=digests[row["model_requested_tag"]],
                    installed_ollama_version=version,
                    commit=commit,
                )
            else:
                observation = execute_hosted_observation(
                    row,
                    provider=provider,
                    clients=hosted_clients,
                    attempt_index=attempt_index,
                    repository_commit=commit,
                )
            append_observation(observation, output)
            output_cache[output] = pd.concat(
                [output_cache[output], pd.DataFrame([observation])],
                ignore_index=True,
            )
            progress.update(1)
            if observation["status"] == "request_error":
                consecutive_request_errors += 1
                if consecutive_request_errors >= 3:
                    console.print(
                        "[bold red]Stopping after three consecutive Ollama request "
                        "errors. Saved attempts can be retried explicitly.[/bold red]"
                    )
                    break
            else:
                consecutive_request_errors = 0
            if stop.stop_requested:
                console.print("[yellow]Execution paused safely after saving the active request.[/yellow]")
                break
    finally:
        progress.close()
        signal.signal(signal.SIGINT, previous_handler)


def main() -> None:
    """Load configuration, preview the plan, and optionally execute planned rows."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, help="Path to experiment JSON")
    parser.add_argument("--repetitions", type=int, help="Override configured repetitions")
    parser.add_argument("--models", nargs="+", help="Subset of configured model keys")
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Execute missing local and hosted observations and append response rows",
    )
    parser.add_argument(
        "--retry-failures",
        action="store_true",
        help="Retry planned conditions that have prior non-success attempts",
    )
    parser.add_argument(
        "--request-timeout",
        type=int,
        default=600,
        help="Maximum seconds for one Ollama request (default: 600)",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Execute without the interactive RUN confirmation",
    )
    args = parser.parse_args()

    config_path = Path(args.config).resolve()
    config = load_config(config_path)
    selected_models = args.models or config["models"]
    disallowed = sorted(set(selected_models) - set(config["models"]))
    if disallowed:
        parser.error(f"models not enabled by config: {', '.join(disallowed)}")
    plan = build_plan(
        config,
        repetitions=args.repetitions,
        models=selected_models,
    )
    summarize_plan(plan)
    if not args.execute:
        console.print("Dry run only. Add [bold]--execute[/bold] to run the plan.")
        return
    if args.request_timeout < 1:
        parser.error("--request-timeout must be at least 1 second")
    if not args.yes:
        confirmation = console.input("Type [bold]RUN[/bold] to continue: ")
        if confirmation.strip() != "RUN":
            console.print("Cancelled.")
            return
    project_root = Path(__file__).resolve().parents[3]
    try:
        execute_plan(
            plan,
            experiment_directory=config_path.parent,
            request_timeout=args.request_timeout,
            retry_failures=args.retry_failures,
            project_root=project_root,
        )
    except (RuntimeError, ValueError, ValidationError, ollama.ResponseError) as error:
        console.print(f"[bold red]{error}[/bold red]")
        sys.exit(1)


if __name__ == "__main__":
    main()

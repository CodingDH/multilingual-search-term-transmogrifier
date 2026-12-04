# Candidate Data Migrations

These tools are not part of routine candidate generation. Use them only for datasets that still contain the corresponding historical layout. The pinned DHQ checkout does not need to be migrated.

| Script | Use it when |
| --- | --- |
| `combine_prompt_service_files.py` | Older candidate outputs are split into one file per service and prompt. |
| `backfill_error_prompt_ids.py` | Historical error logs lack prompt IDs. |
| `normalize_service_observation_files.py` | Candidate CSVs still contain columns belonging to other services. |

Run from the repository root. Each tool previews by default; add `--apply` only after checking the preview and confirming the target dataset. Use `--help` for the available scope options.

```bash
python -m scripts.candidate_generation.migrations.combine_prompt_service_files --data-directory datasets --term digital_humanities
python -m scripts.candidate_generation.migrations.backfill_error_prompt_ids --data-directory datasets
python -m scripts.candidate_generation.migrations.normalize_service_observation_files --data-directory datasets --term digital_humanities
```

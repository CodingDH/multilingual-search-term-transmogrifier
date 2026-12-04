"""Build a read-only explorer snapshot from versioned prompt observations."""

import csv
import json
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.analysis.explore_confidence_within_variant import DH_PROMPT_SETS
from scripts.review.review_signals import has_rationale, known_scripts, score_attempt, script_outliers
DATA = ROOT / "datasets/candidate_terms/digital_humanities/prompt_services"
OUTPUT = ROOT / "html_files/prompt_comparison_data.json"
SERVICES = ("llama", "gemma", "qwen", "mistral", "openai", "claude", "gemini", "deepseek")
SCRIPT_ORDER = ("claude", "openai", "gemini", "deepseek", "llama", "gemma", "qwen", "mistral")
BASELINES = {"wikipedia": "Wikipedia", "gt": "Google Translate", "enmt": "EasyNMT", "lingvanex": "Lingvanex"}
HISTORICAL = DH_PROMPT_SETS["historical"]
REVISED = DH_PROMPT_SETS["revised"]
PAIRS = {
    "Minimal": (HISTORICAL["minimal"], REVISED["minimal"]),
    "Fluent speaker vs. fluent scholar": (HISTORICAL["fluent_speaker"], REVISED["fluent_scholar"]),
}


def normalize(text):
    """Match the analysis notebooks' minimal normalization."""
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def observed_at(value):
    """Sort dated attempts in UTC, using file order to break ties."""
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)


def export():
    """Pair the latest saved attempts within each prompt ID and write a local snapshot."""
    csv.field_size_limit(10_000_000)
    prompt_ids = {prompt for pair in PAIRS.values() for prompt in pair}
    with (ROOT / "datasets/metadata_files/language_codes_comprehensive.csv").open(encoding="utf-8-sig", newline="") as source:
        names = {row["language_code"]: row["language_name"] for row in csv.DictReader(source)}
    with (ROOT / "datasets/metadata_files/prompt_registry.csv").open(encoding="utf-8-sig", newline="") as source:
        prompts = {row["prompt_id"]: row for row in csv.DictReader(source) if row["prompt_id"] in prompt_ids}
    baseline_data = {}
    for service, label in BASELINES.items():
        candidates = {}
        path = DATA.parent / "direct_services" / f"{service}_translations.csv"
        with path.open(encoding="utf-8-sig", newline="") as source:
            for row in csv.DictReader(source):
                code = row["language_code"]
                if code not in names or row["term_source"].casefold() != "digital humanities":
                    continue
                when = observed_at(row.get("coding_dh_generated_at_utc") or row.get("coding_dh_date") or "")
                if code not in candidates or when >= candidates[code][0]:
                    candidates[code] = (when, row.get(f"{service}_translated_term") or "")
        for code, (_, candidate) in candidates.items():
            if candidate.strip():
                baseline_data.setdefault(code, {})[label] = candidate
    with (DATA.parent / "evaluation/automated_review_signals.csv").open(encoding="utf-8-sig", newline="") as source:
        historical_flags = {
            row["language_code"]: row["automated_review_signals"] for row in csv.DictReader(source)
        }
    latest = {}
    for service in SERVICES:
        with (DATA / f"{service}_translations.csv").open(encoding="utf-8-sig", newline="") as source:
            for row in csv.DictReader(source):
                code, prompt = row["language_code"], row["prompt_id"]
                if code not in names or prompt not in prompt_ids or row["term_source"].casefold() != "digital humanities":
                    continue
                key = (code, service, prompt)
                timestamp = row["coding_dh_generated_at_utc"]
                if key in latest and observed_at(timestamp) < observed_at(latest[key]["timestamp"]):
                    continue
                latest[key] = {
                    "candidate": row.get(f"{service}_translated_term") or "",
                    "rationale": row.get(f"{service}_translation_rationale") or "",
                    "model": row.get("model_identifier") or "",
                    "timestamp": timestamp,
                }
    comparisons = []
    for label, (historical, revised) in PAIRS.items():
        rows = []
        for code, name in names.items():
            scripts_by_prompt = {}
            for prompt in (historical, revised):
                attempts = {svc: latest.get((code, svc, prompt)) or {} for svc in SCRIPT_ORDER}
                scripts_by_prompt[prompt] = known_scripts({
                    svc: attempt.get("candidate") for svc, attempt in attempts.items()
                    if has_rationale(attempt.get("rationale"))
                })
            outliers_by_prompt = {p: script_outliers(scripts) for p, scripts in scripts_by_prompt.items()}
            for service in SERVICES:
                old = latest.get((code, service, historical))
                new = latest.get((code, service, revised))
                a, b = (normalize((side or {}).get("candidate", "")) for side in (old, new))
                status = ("Same form" if a == b else "Changed form") if a and b else "Missing candidate"
                flags = {}
                for side, prompt, attempt in (("old", historical, old), ("new", revised, new)):
                    flags[side] = score_attempt(attempt, code, name, "Digital Humanities", expect_english=prompt in PAIRS["Minimal"])
                    cohort = scripts_by_prompt[prompt]
                    if service in cohort and len(cohort) >= 2:
                        flags[side]["script_disagreement"] = service in outliers_by_prompt[prompt]
                changes = {}
                for signal in flags["old"].keys() | flags["new"].keys():
                    before, after = (flags[side].get(signal) for side in ("old", "new"))
                    if not (before or after):
                        continue
                    if before is None or after is None or (
                        signal == "script_disagreement" and scripts_by_prompt[historical].keys() != scripts_by_prompt[revised].keys()
                    ):
                        changes[signal] = "Not comparable"
                    else:
                        changes[signal] = "Persistent" if before and after else "Newly flagged" if after else "No longer flagged"
                rows.append({"code": code, "name": name, "service": service, "old": old, "new": new,
                             "old_form": a, "new_form": b, "status": status,
                             "flags": {side: sorted(k for k, v in checks.items() if v) for side, checks in flags.items()},
                             "flag_changes": changes})
        comparisons.append({"label": label, "historical": historical, "revised": revised, "rows": rows})
    payload = {"schema_version": 2, "comparisons": comparisons, "prompts": prompts, "baselines": baseline_data, "historical_flags": historical_flags}
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {OUTPUT.name}: {len(names)} languages, {len(comparisons)} comparisons")


if __name__ == "__main__":
    export()

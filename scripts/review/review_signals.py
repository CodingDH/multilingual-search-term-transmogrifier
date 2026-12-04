"""Shared automated review rules for saved candidate and rationale observations."""

from collections import Counter

from scripts.review.analyze_scripts import detect_dominant_script
from scripts.review.translation_classifier import (
    curate_translation, has_extreme_term_length, has_placeholder_claim,
    has_short_translation, has_source_leakage, has_unexpected_rationale_language,
    has_unicode_escape, is_language_name_term, is_refusal_rationale,
    is_repetition_loop, is_transliteration_rationale, script_mix_detail,
)

PLACEHOLDER_RATIONALES = {
    "no rationale provided", "no rationale", "n/a", "none", "not applicable",
    "no explanation provided", "no reason provided",
}
TERM_SIGNALS = (
    "mixed_script", "romanization", "placeholder_term", "source_term", "repetition_loop",
    "extreme_term_length", "unicode_escape", "short_translation", "language_name_term", "any_mixing",
)
ENGLISH_RATIONALE_SIGNALS = {
    "refusal_rationale": is_refusal_rationale,
    "transliteration_rationale": is_transliteration_rationale,
    "placeholder_rationale": has_placeholder_claim,
    "unexpected_rationale_language": has_unexpected_rationale_language,
}


def has_rationale(value):
    """Return whether a rationale is present and is not a known placeholder."""
    return isinstance(value, str) and bool(value.strip()) and value.strip().rstrip(".").lower() not in PLACEHOLDER_RATIONALES


def candidate_signals(candidate, language_code, language_name, source_term):
    """Evaluate the notebook's candidate checks for one nonblank term."""
    if not isinstance(candidate, str) or not candidate.strip():
        return {}
    _, action = curate_translation(candidate)
    return {
        "mixed_script": action == "nulled",
        "romanization": action == "stripped",
        "placeholder_term": action == "placeholder",
        "source_term": language_code != "en" and has_source_leakage(candidate, source_term),
        "repetition_loop": is_repetition_loop(candidate),
        "extreme_term_length": has_extreme_term_length(candidate),
        "unicode_escape": has_unicode_escape(candidate),
        "short_translation": has_short_translation(candidate),
        "language_name_term": isinstance(language_name, str) and bool(language_name) and is_language_name_term(candidate, language_name),
        "any_mixing": bool(script_mix_detail(candidate).get("any_mixing")),
    }


def rationale_signals(rationale, *, expect_english):
    """Evaluate English-oriented rationale checks only for the applicable prompt roles."""
    if not expect_english or not isinstance(rationale, str) or not rationale.strip():
        return {}
    return {name: check(rationale) for name, check in ENGLISH_RATIONALE_SIGNALS.items()}


def known_scripts(candidates):
    """Detect each service's dominant script in one language and prompt cohort."""
    scripts = {}
    for service, candidate in candidates.items():
        if isinstance(candidate, str) and candidate.strip() not in ("", "nan"):
            script = detect_dominant_script(candidate)
            if script != "Unknown":
                scripts[service] = script
    return scripts


def script_outliers(scripts):
    """Map outlier services to the modal script, retaining the original first-seen tie rule."""
    if len(set(scripts.values())) < 2:
        return {}
    modal = Counter(scripts.values()).most_common(1)[0][0]
    return {service: modal for service, script in scripts.items() if script != modal}


def score_attempt(attempt, language_code, language_name, source_term, *, expect_english):
    """Return evaluated signals; omitted keys indicate unavailable evidence, not negative flags."""
    if attempt is None:
        return {}
    candidate, rationale = attempt["candidate"], attempt["rationale"]
    result = candidate_signals(candidate, language_code, language_name, source_term)
    has_candidate = candidate.strip() not in ("", "nan")
    paired_rationale = has_rationale(rationale)
    if has_candidate or paired_rationale:
        result["missing_rationale"] = has_candidate != paired_rationale
    result.update(rationale_signals(rationale, expect_english=expect_english))
    return result

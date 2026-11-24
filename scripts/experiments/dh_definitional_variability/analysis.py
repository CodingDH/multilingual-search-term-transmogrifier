"""Comparison utilities for the definitional-variability experiment.

The functions keep descriptive, lexical, reuse, and semantic comparisons
separate so no single similarity score is treated as conceptual agreement.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Sequence
from difflib import SequenceMatcher
from itertools import combinations

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from scripts.analysis.build_historic_reference_convergence import (
    normalize_translation as normalize_conservative,
)
from scripts.analysis.explore_disagreements import normalize as normalize_aggressive


WORD_PATTERN = re.compile(r"[^\W_]+(?:[’'-][^\W_]+)*", flags=re.UNICODE)
SENTENCE_PATTERN = re.compile(r"(?<=[.!?])\s+")
ENGLISH_LANGUAGE_MARKERS = frozenset(
    "the and that this these those is are was were be been being of to in for "
    "with as by from which who its it they their them not into through within "
    "between also can how what when where while than such more most".split()
)
FRENCH_LANGUAGE_MARKERS = frozenset(
    "le la les un une des du de et est sont être dans pour avec comme par qui "
    "que quoi dont son sa ses leur leurs il elle ils elles ce cet cette ces aux "
    "au sur entre également peut comment plus ainsi afin lorsque où tout tous "
    "toute toutes notamment".split()
)


def normalize_exact(value: object) -> str:
    """Return stored text unchanged, converting missing values to an empty string."""
    return "" if pd.isna(value) else str(value)


def normalize_minimal(value: object) -> str:
    """Apply Unicode NFKC, case folding, and whitespace normalization."""
    if pd.isna(value):
        return ""
    text = unicodedata.normalize("NFKC", str(value)).casefold()
    return " ".join(text.split())


NORMALIZERS = {
    "exact": normalize_exact,
    "minimal": normalize_minimal,
    "conservative": normalize_conservative,
    "aggressive": normalize_aggressive,
}


def word_tokens(value: object) -> list[str]:
    """Return case-folded Unicode word-like tokens for English-French analysis."""
    return WORD_PATTERN.findall(normalize_minimal(value))


def english_french_language_signal(
    value: object,
    minimum_markers: int = 6,
    mixed_minimum_each: int = 3,
    mixed_minority_share: float = 0.15,
) -> dict[str, object]:
    """Classify transparent English/French lexical evidence in one rationale.

    The heuristic is intentionally limited to this two-language experiment. It
    counts high-frequency function words that are distinctive between English
    and French, labels substantial evidence from both sets as mixed, and leaves
    short or weakly marked text undetermined. Quoted names can contribute to a
    mixed label, so results identify code-switching candidates for inspection
    rather than serving as ground-truth language annotations.
    """
    tokens = word_tokens(value)
    english_count = sum(token in ENGLISH_LANGUAGE_MARKERS for token in tokens)
    french_count = sum(token in FRENCH_LANGUAGE_MARKERS for token in tokens)
    total = english_count + french_count
    if total < minimum_markers:
        label = "undetermined"
    else:
        english_share = english_count / total
        has_both = english_count >= mixed_minimum_each and french_count >= mixed_minimum_each
        if has_both and mixed_minority_share <= english_share <= 1 - mixed_minority_share:
            label = "mixed_en_fr"
        elif english_count > french_count:
            label = "english_dominant"
        elif french_count > english_count:
            label = "french_dominant"
        else:
            label = "undetermined"
    return {
        "observed_rationale_language": label,
        "english_marker_count": english_count,
        "french_marker_count": french_count,
        "language_marker_count": total,
    }


def count_sentences(value: object) -> int:
    """Estimate sentence count from terminal punctuation in non-empty text."""
    text = normalize_exact(value).strip()
    return 0 if not text else len(SENTENCE_PATTERN.split(text))


def add_descriptive_metrics(frame: pd.DataFrame, text_col: str) -> pd.DataFrame:
    """Add character, word, sentence, and vocabulary counts for one text column.

    Parameters
    ----------
    frame : pandas.DataFrame
        Observation-level experiment data.
    text_col : str
        Column containing the text to describe.

    Returns
    -------
    pandas.DataFrame
        A copy with four columns prefixed by ``text_col``.
    """
    result = frame.copy()
    tokens = result[text_col].map(word_tokens)
    result[f"{text_col}_character_count"] = result[text_col].fillna("").str.len()
    result[f"{text_col}_word_count"] = tokens.str.len()
    result[f"{text_col}_sentence_count"] = result[text_col].map(count_sentences)
    result[f"{text_col}_vocabulary_size"] = tokens.map(lambda values: len(set(values)))
    return result


def mask_terms(value: object, terms: Iterable[object], replacement: str = " MASK ") -> str:
    """Replace supplied task terms while preserving the remainder of a rationale.

    Empty terms and one-character values are ignored. Longer strings are replaced
    first so a full phrase is masked before any component that it contains.
    """
    text = normalize_exact(value)
    cleaned = {
        str(term).strip()
        for term in terms
        if not pd.isna(term) and len(str(term).strip()) > 1
    }
    for term in sorted(cleaned, key=len, reverse=True):
        escaped = re.escape(term)
        pattern = (
            rf"(?<!\w){escaped}(?!\w)"
            if term[0].isalnum() and term[-1].isalnum()
            else escaped
        )
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    return " ".join(text.split())


def _jaccard_similarity(left: Sequence[str], right: Sequence[str]) -> float:
    left_set, right_set = set(left), set(right)
    union = left_set | right_set
    return 1.0 if not union else len(left_set & right_set) / len(union)


def smith_waterman_token_alignment(
    left: Sequence[str],
    right: Sequence[str],
    match_score: int = 2,
    mismatch_score: int = -1,
    gap_score: int = -1,
) -> dict[str, float | int]:
    """Measure the strongest local token reuse between two texts.

    Returns the raw local-alignment score, a score normalized by the shorter
    sequence's maximum possible match, and exact-match coverage of that shorter
    sequence within the best local alignment.
    """
    if not left or not right:
        return {"local_alignment_score": 0, "local_alignment_normalized": 0.0, "local_reuse_coverage": 0.0}

    scores = np.zeros((len(left) + 1, len(right) + 1), dtype=int)
    pointers = np.zeros_like(scores, dtype=np.int8)
    best_score = best_i = best_j = 0

    for i, left_token in enumerate(left, start=1):
        for j, right_token in enumerate(right, start=1):
            diagonal = scores[i - 1, j - 1] + (
                match_score if left_token == right_token else mismatch_score
            )
            choices = (0, diagonal, scores[i - 1, j] + gap_score, scores[i, j - 1] + gap_score)
            score = max(choices)
            scores[i, j] = score
            pointers[i, j] = choices.index(score)
            if score > best_score:
                best_score, best_i, best_j = score, i, j

    exact_matches = 0
    i, j = best_i, best_j
    while i > 0 and j > 0 and scores[i, j] > 0:
        pointer = pointers[i, j]
        if pointer == 1:
            exact_matches += int(left[i - 1] == right[j - 1])
            i, j = i - 1, j - 1
        elif pointer == 2:
            i -= 1
        elif pointer == 3:
            j -= 1
        else:
            break

    shorter_length = min(len(left), len(right))
    return {
        "local_alignment_score": int(best_score),
        "local_alignment_normalized": best_score / (match_score * shorter_length),
        "local_reuse_coverage": exact_matches / shorter_length,
    }


def pairwise_similarity_table(
    frame: pd.DataFrame,
    text_col: str,
    group_cols: Sequence[str],
    repetition_col: str = "repetition_index",
    tfidf_fit_texts: Iterable[object] | None = None,
) -> pd.DataFrame:
    """Calculate transparent lexical and reuse metrics for every within-group pair.

    TF-IDF is fitted once across ``tfidf_fit_texts`` when supplied, or across
    the analyzed text otherwise. Passing the same fitting corpus to masked and
    unmasked calls makes their scores directly comparable. Conditions with more
    than two repetitions produce every pair rather than only adjacent runs.
    """
    working = frame.dropna(subset=[text_col]).copy()
    if working.empty:
        return pd.DataFrame()

    corpus = working[text_col].map(normalize_minimal).tolist()
    fitting_corpus = (
        [normalize_minimal(value) for value in tfidf_fit_texts]
        if tfidf_fit_texts is not None
        else corpus
    )
    vectorizer = TfidfVectorizer(token_pattern=r"(?u)\b[^\W_]+\b", ngram_range=(1, 2))
    vectorizer.fit(fitting_corpus)
    tfidf = vectorizer.transform(corpus)
    working["_tfidf_row"] = range(len(working))

    records: list[dict[str, object]] = []
    for keys, group in working.groupby(list(group_cols), dropna=False):
        key_values = keys if isinstance(keys, tuple) else (keys,)
        base = dict(zip(group_cols, key_values))
        ordered = group.sort_values(repetition_col)
        for (_, left), (_, right) in combinations(ordered.iterrows(), 2):
            left_text = normalize_minimal(left[text_col])
            right_text = normalize_minimal(right[text_col])
            left_tokens = word_tokens(left_text)
            right_tokens = word_tokens(right_text)
            alignment = smith_waterman_token_alignment(left_tokens, right_tokens)
            records.append(
                {
                    **base,
                    "left_repetition": left[repetition_col],
                    "right_repetition": right[repetition_col],
                    "left_word_count": len(left_tokens),
                    "right_word_count": len(right_tokens),
                    "word_count_difference": abs(len(left_tokens) - len(right_tokens)),
                    "sequence_similarity": SequenceMatcher(None, left_text, right_text).ratio(),
                    "token_jaccard_similarity": _jaccard_similarity(left_tokens, right_tokens),
                    "tfidf_cosine_similarity": cosine_similarity(
                        tfidf[left["_tfidf_row"]], tfidf[right["_tfidf_row"]]
                    )[0, 0],
                    **alignment,
                }
            )
    return pd.DataFrame(records)


def add_embedding_similarity(
    pairs: pd.DataFrame,
    observations: pd.DataFrame,
    text_col: str,
    group_cols: Sequence[str],
    model_name: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    repetition_col: str = "repetition_index",
) -> pd.DataFrame:
    """Add multilingual sentence-embedding cosine similarity to an existing pair table.

    The model is loaded only when this function is called, avoiding an implicit
    download during the transparent lexical analysis.
    """
    from sentence_transformers import SentenceTransformer

    working = observations.dropna(subset=[text_col]).copy()
    model = SentenceTransformer(model_name)
    embeddings = model.encode(
        working[text_col].map(normalize_minimal).tolist(),
        normalize_embeddings=True,
        show_progress_bar=True,
    )
    keys = [*group_cols, repetition_col]
    embedding_lookup = {
        tuple(row[column] for column in keys): embeddings[index]
        for index, (_, row) in enumerate(working.iterrows())
    }

    result = pairs.copy()
    similarities = []
    for _, row in result.iterrows():
        group_key = tuple(row[column] for column in group_cols)
        left = embedding_lookup[(*group_key, row["left_repetition"])]
        right = embedding_lookup[(*group_key, row["right_repetition"])]
        similarities.append(float(np.dot(left, right)))
    result["embedding_cosine_similarity"] = similarities
    result["embedding_model"] = model_name
    return result


def distinctive_terms_weighted_log_odds(
    frame: pd.DataFrame,
    text_col: str,
    group_col: str,
    group_a: object,
    group_b: object,
    min_document_frequency: int = 2,
    prior_strength: float = 100.0,
) -> pd.DataFrame:
    """Rank terms distinguishing two aggregated corpora with weighted log odds.

    Positive z-scores distinguish ``group_a`` and negative scores distinguish
    ``group_b``. This is intended for adequately repeated condition corpora,
    not pairwise rationale similarity or a small preliminary subset.
    """
    subset = frame[frame[group_col].isin([group_a, group_b])].dropna(subset=[text_col])
    vectorizer = CountVectorizer(
        token_pattern=r"(?u)\b[^\W_]+\b",
        ngram_range=(1, 2),
        min_df=min_document_frequency,
    )
    matrix = vectorizer.fit_transform(subset[text_col].map(normalize_minimal))
    labels = subset[group_col].to_numpy()
    counts_a = np.asarray(matrix[labels == group_a].sum(axis=0)).ravel().astype(float)
    counts_b = np.asarray(matrix[labels == group_b].sum(axis=0)).ravel().astype(float)
    pooled = counts_a + counts_b
    alpha = prior_strength * pooled / pooled.sum()
    alpha_zero = alpha.sum()
    total_a, total_b = counts_a.sum(), counts_b.sum()
    delta = np.log((counts_a + alpha) / (total_a + alpha_zero - counts_a - alpha))
    delta -= np.log((counts_b + alpha) / (total_b + alpha_zero - counts_b - alpha))
    variance = 1 / (counts_a + alpha) + 1 / (counts_b + alpha)
    z_score = delta / np.sqrt(variance)
    return pd.DataFrame(
        {
            "term": vectorizer.get_feature_names_out(),
            f"{group_a}_count": counts_a.astype(int),
            f"{group_b}_count": counts_b.astype(int),
            "weighted_log_odds": delta,
            "z_score": z_score,
            "distinctive_for": np.where(z_score >= 0, str(group_a), str(group_b)),
        }
    ).sort_values("z_score", ascending=False, ignore_index=True)


def dunning_log_likelihood(
    frame: pd.DataFrame,
    text_col: str,
    group_col: str,
    group_a: object,
    group_b: object,
    min_document_frequency: int = 2,
) -> pd.DataFrame:
    """Calculate signed Dunning log-likelihood for two aggregated corpora."""
    subset = frame[frame[group_col].isin([group_a, group_b])].dropna(subset=[text_col])
    vectorizer = CountVectorizer(
        token_pattern=r"(?u)\b[^\W_]+\b",
        ngram_range=(1, 2),
        min_df=min_document_frequency,
    )
    matrix = vectorizer.fit_transform(subset[text_col].map(normalize_minimal))
    labels = subset[group_col].to_numpy()
    observed_a = np.asarray(matrix[labels == group_a].sum(axis=0)).ravel().astype(float)
    observed_b = np.asarray(matrix[labels == group_b].sum(axis=0)).ravel().astype(float)
    total_a, total_b = observed_a.sum(), observed_b.sum()
    pooled_rate = (observed_a + observed_b) / (total_a + total_b)
    expected_a, expected_b = total_a * pooled_rate, total_b * pooled_rate

    def contribution(observed: np.ndarray, expected: np.ndarray) -> np.ndarray:
        result = np.zeros_like(observed, dtype=float)
        valid = (observed > 0) & (expected > 0)
        result[valid] = observed[valid] * np.log(observed[valid] / expected[valid])
        return result

    statistic = 2 * (contribution(observed_a, expected_a) + contribution(observed_b, expected_b))
    direction = np.sign(observed_a / total_a - observed_b / total_b)
    return pd.DataFrame(
        {
            "term": vectorizer.get_feature_names_out(),
            f"{group_a}_count": observed_a.astype(int),
            f"{group_b}_count": observed_b.astype(int),
            "log_likelihood": statistic,
            "signed_log_likelihood": statistic * direction,
            "distinctive_for": np.where(direction >= 0, str(group_a), str(group_b)),
        }
    ).sort_values("signed_log_likelihood", ascending=False, ignore_index=True)

#!/usr/bin/env python3
"""Embed experiment rationales and compare them with Heppler DH definitions."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from rich.console import Console
from rich.table import Table
from sentence_transformers import SentenceTransformer


DEFAULT_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DEFAULT_EXPERIMENT = "dh_definitional_variability_v1"
console = Console()


def project_root() -> Path:
    """Return the repository root from this script's stable location."""
    return Path(__file__).resolve().parents[3]


def model_slug(model_name: str) -> str:
    """Convert a model identifier into a filesystem-safe directory name."""
    return re.sub(r"[^a-z0-9]+", "_", model_name.casefold()).strip("_")


def file_sha256(path: Path) -> str:
    """Calculate a source-file checksum for embedding provenance."""
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_rationales(output_dir: Path, experiment_id: str) -> pd.DataFrame:
    """Load successful English-target rationales from one experiment."""
    files = sorted(output_dir.glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"No model output CSVs found in {output_dir}")
    frame = pd.concat([pd.read_csv(path) for path in files], ignore_index=True)
    frame = frame[
        frame["experiment_id"].eq(experiment_id)
        & frame["status"].eq("success")
        & frame["target_language_code"].eq("en")
    ].copy()
    frame["rationale_text"] = frame["candidate_rationale"].fillna(
        frame["definition_rationale"]
    )
    frame["rationale_type"] = frame["task_type"].map(
        {
            "candidate_generation": "translation",
            "translation_judge": "translation",
            "definition": "definition",
            "definition_judge": "definition",
        }
    )
    required = [
        "experiment_id", "task_type", "rationale_type", "target_language_code",
        "target_language_name", "model_service", "model_requested_tag", "model_digest",
        "prompt_role", "repetition_index", "rationale_text",
    ]
    missing = [column for column in required if column not in frame.columns]
    if missing:
        raise ValueError(f"Experiment outputs lack required columns: {missing}")
    result = frame[required].reset_index(drop=True)
    if result.empty:
        raise ValueError(f"No successful English-target rationales for {experiment_id}")
    if result["rationale_text"].fillna("").str.strip().eq("").any():
        raise ValueError("Successful experiment rows include empty rationales")
    return result


def tokenizer_lengths(model: SentenceTransformer, texts: list[str]) -> np.ndarray:
    """Count tokens before truncation using the embedding model's tokenizer."""
    return np.asarray(
        [
            len(
                model.tokenizer(
                    text,
                    add_special_tokens=True,
                    truncation=False,
                    verbose=False,
                )["input_ids"]
            )
            for text in texts
        ],
        dtype=int,
    )


def encode_texts(
    model: SentenceTransformer,
    texts: list[str],
) -> tuple[np.ndarray, np.ndarray]:
    """Embed complete documents by averaging token-bounded chunk embeddings."""
    content_limit = model.max_seq_length - 2
    chunks: list[str] = []
    document_indices: list[int] = []
    chunk_counts = np.zeros(len(texts), dtype=int)
    for document_index, text in enumerate(texts):
        token_ids = model.tokenizer.encode(
            text,
            add_special_tokens=False,
            truncation=False,
            verbose=False,
        )
        document_chunks = [
            token_ids[start : start + content_limit]
            for start in range(0, len(token_ids), content_limit)
        ] or [[]]
        chunk_counts[document_index] = len(document_chunks)
        for token_chunk in document_chunks:
            chunks.append(
                model.tokenizer.decode(
                    token_chunk,
                    skip_special_tokens=True,
                    clean_up_tokenization_spaces=True,
                )
            )
            document_indices.append(document_index)

    chunk_embeddings = model.encode(
        chunks,
        batch_size=32,
        show_progress_bar=True,
        normalize_embeddings=True,
        convert_to_numpy=True,
    ).astype(np.float32)
    document_embeddings = np.zeros(
        (len(texts), chunk_embeddings.shape[1]), dtype=np.float32
    )
    for document_index, embedding in zip(document_indices, chunk_embeddings):
        document_embeddings[document_index] += embedding
    norms = np.linalg.norm(document_embeddings, axis=1, keepdims=True)
    document_embeddings /= np.where(norms == 0, 1, norms)
    return document_embeddings, chunk_counts


def matched_task_similarity(metadata: pd.DataFrame, embeddings: np.ndarray) -> pd.DataFrame:
    """Compare translation and definition rationales from the same condition."""
    keys = [
        "experiment_id", "target_language_code", "model_service", "prompt_role",
        "repetition_index",
    ]
    working = metadata.reset_index(names="embedding_row")
    translations = working[working["rationale_type"].eq("translation")].copy()
    definitions = working[working["rationale_type"].eq("definition")].copy()
    pairs = translations.merge(
        definitions,
        on=keys,
        suffixes=("_translation", "_definition"),
        validate="one_to_one",
    )
    pairs["embedding_cosine_similarity"] = [
        float(np.dot(embeddings[left], embeddings[right]))
        for left, right in zip(
            pairs["embedding_row_translation"],
            pairs["embedding_row_definition"],
        )
    ]
    return pairs[
        [
            *keys,
            "embedding_cosine_similarity",
            "token_count_translation", "chunk_count_translation",
            "token_count_definition", "chunk_count_definition",
        ]
    ]


def heppler_comparisons(
    rationale_metadata: pd.DataFrame,
    rationale_embeddings: np.ndarray,
    heppler_metadata: pd.DataFrame,
    heppler_embeddings: np.ndarray,
    top_k: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return rationale-level Heppler summaries and ranked nearest definitions."""
    similarities = rationale_embeddings @ heppler_embeddings.T
    centroid = heppler_embeddings.mean(axis=0)
    centroid /= np.linalg.norm(centroid)
    centroid_similarity = rationale_embeddings @ centroid
    top_indices = np.argpartition(-similarities, kth=top_k - 1, axis=1)[:, :top_k]
    top_indices = np.take_along_axis(
        top_indices,
        np.argsort(-np.take_along_axis(similarities, top_indices, axis=1), axis=1),
        axis=1,
    )

    summaries: list[dict[str, object]] = []
    neighbors: list[dict[str, object]] = []
    rationale_keys = [
        "experiment_id", "task_type", "rationale_type", "target_language_code",
        "model_service", "prompt_role", "repetition_index",
    ]
    for rationale_row, rationale in rationale_metadata.iterrows():
        indices = top_indices[rationale_row]
        scores = similarities[rationale_row, indices]
        nearest = heppler_metadata.iloc[indices[0]]
        base = {key: rationale[key] for key in rationale_keys}
        summaries.append(
            {
                **base,
                "heppler_nearest_similarity": float(scores[0]),
                "heppler_top_k_mean_similarity": float(scores.mean()),
                "heppler_centroid_similarity": float(centroid_similarity[rationale_row]),
                "heppler_nearest_row": int(indices[0]),
                "heppler_nearest_name": nearest["name"],
                "heppler_nearest_date": nearest["date"],
                "heppler_nearest_quote": nearest["quote"],
                "top_k": top_k,
                "rationale_token_count": int(rationale["token_count"]),
                "rationale_chunk_count": int(rationale["chunk_count"]),
            }
        )
        for rank, (heppler_row, score) in enumerate(zip(indices, scores), start=1):
            definition = heppler_metadata.iloc[heppler_row]
            neighbors.append(
                {
                    **base,
                    "rank": rank,
                    "embedding_cosine_similarity": float(score),
                    "heppler_row": int(heppler_row),
                    "heppler_name": definition["name"],
                    "heppler_date": definition["date"],
                    "heppler_quote": definition["quote"],
                    "heppler_token_count": int(definition["token_count"]),
                    "heppler_chunk_count": int(definition["chunk_count"]),
                }
            )
    return pd.DataFrame(summaries), pd.DataFrame(neighbors)


def write_summary_table(
    rationales: pd.DataFrame,
    heppler: pd.DataFrame,
    matched: pd.DataFrame,
    output_dir: Path,
) -> None:
    """Print a concise audit after writing derived artifacts."""
    table = Table(title="Embedding analysis complete")
    table.add_column("Measure")
    table.add_column("Value", justify="right")
    table.add_row("Experiment rationales", f"{len(rationales):,}")
    table.add_row("Heppler definitions", f"{len(heppler):,}")
    table.add_row("Matched translation-definition pairs", f"{len(matched):,}")
    table.add_row("Chunked rationales", f"{int(rationales['chunk_count'].gt(1).sum()):,}")
    table.add_row("Chunked Heppler definitions", f"{int(heppler['chunk_count'].gt(1).sum()):,}")
    console.print(table)
    console.print(f"Derived artifacts: [bold]{output_dir}[/bold]")


def parse_args() -> argparse.Namespace:
    """Parse the small set of reproducibility controls for this analysis."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment-id", default=DEFAULT_EXPERIMENT)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--force", action="store_true", help="Replace an existing model-specific analysis directory.")
    return parser.parse_args()


def main() -> None:
    """Build embedding vectors and cross-corpus similarity artifacts."""
    args = parse_args()
    if args.top_k < 1:
        raise ValueError("--top-k must be at least 1")

    root = project_root()
    experiment_dir = root / "experiments" / "dh_definitional_variability"
    heppler_path = experiment_dir / "datasets" / "dayofquotes_full.csv"
    output_dir = experiment_dir / "datasets" / "derived" / "embeddings" / model_slug(args.model)
    if output_dir.exists() and any(output_dir.iterdir()) and not args.force:
        raise FileExistsError(f"Derived analysis already exists: {output_dir}. Add --force to replace it.")
    output_dir.mkdir(parents=True, exist_ok=True)

    rationales = load_rationales(
        experiment_dir / "datasets" / "model_outputs", args.experiment_id
    )
    heppler = pd.read_csv(heppler_path)[["quote", "name", "date"]].copy()
    if heppler["quote"].fillna("").str.strip().eq("").any():
        raise ValueError("Heppler corpus includes empty definitions")

    console.print(f"Loading [bold]{args.model}[/bold] from the local model cache")
    model = SentenceTransformer(args.model, local_files_only=True)
    rationale_texts = rationales["rationale_text"].astype(str).tolist()
    heppler_texts = heppler["quote"].astype(str).tolist()
    rationales["token_count"] = tokenizer_lengths(model, rationale_texts)
    heppler["token_count"] = tokenizer_lengths(model, heppler_texts)

    rationale_embeddings, rationale_chunk_counts = encode_texts(model, rationale_texts)
    heppler_embeddings, heppler_chunk_counts = encode_texts(model, heppler_texts)
    rationales["chunk_count"] = rationale_chunk_counts
    heppler["chunk_count"] = heppler_chunk_counts
    matched = matched_task_similarity(rationales, rationale_embeddings)
    heppler_summary, heppler_neighbors = heppler_comparisons(
        rationales,
        rationale_embeddings,
        heppler,
        heppler_embeddings,
        args.top_k,
    )

    np.save(output_dir / "rationale_embeddings.npy", rationale_embeddings)
    np.save(output_dir / "heppler_embeddings.npy", heppler_embeddings)
    rationales.to_csv(output_dir / "rationale_embedding_metadata.csv", index=False)
    heppler.to_csv(output_dir / "heppler_embedding_metadata.csv", index=False)
    matched.to_csv(output_dir / "matched_task_similarity.csv", index=False)
    heppler_summary.to_csv(output_dir / "rationale_heppler_similarity.csv", index=False)
    heppler_neighbors.to_csv(output_dir / "rationale_heppler_neighbors.csv", index=False)
    provenance = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "experiment_id": args.experiment_id,
        "target_language_codes": ["en"],
        "embedding_model": args.model,
        "embedding_dimension": int(rationale_embeddings.shape[1]),
        "model_max_sequence_length": int(model.max_seq_length),
        "long_text_strategy": "mean of normalized non-overlapping token-chunk embeddings, renormalized",
        "top_k": args.top_k,
        "heppler_source_file": str(heppler_path.relative_to(root)),
        "heppler_source_sha256": file_sha256(heppler_path),
        "rationale_rows": len(rationales),
        "heppler_rows": len(heppler),
    }
    (output_dir / "provenance.json").write_text(
        json.dumps(provenance, indent=2) + "\n", encoding="utf-8"
    )
    write_summary_table(rationales, heppler, matched, output_dir)


if __name__ == "__main__":
    main()

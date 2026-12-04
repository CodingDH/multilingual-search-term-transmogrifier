"""Shared token-aware document embedding helpers."""

from __future__ import annotations

import numpy as np
from sentence_transformers import SentenceTransformer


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

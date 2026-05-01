"""Benchmarking module for percentile ranking and similar essay retrieval.

Uses pre-computed training set embeddings and score distributions.
Falls back gracefully when pre-computed data is unavailable.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

MODELS_DIR = Path(__file__).resolve().parents[1] / "models"
EMBEDDINGS_PATH = MODELS_DIR / "training_embeddings.npy"
DISTRIBUTIONS_PATH = MODELS_DIR / "score_distributions.npz"

CRITERIA = ["structure", "clarity", "argument", "grammar"]

# Cache
_score_distributions: dict[str, np.ndarray] | None = None
_training_embeddings: np.ndarray | None = None


def _load_distributions() -> dict[str, np.ndarray]:
    """Load pre-computed score distributions."""
    global _score_distributions
    if _score_distributions is not None:
        return _score_distributions

    if not DISTRIBUTIONS_PATH.exists():
        _score_distributions = {}
        return _score_distributions

    try:
        data = np.load(DISTRIBUTIONS_PATH)
        _score_distributions = {key: data[key] for key in data.files}
        print(f"[Benchmark] Loaded score distributions for {list(_score_distributions.keys())}")
    except Exception as e:
        print(f"[Benchmark] Failed to load distributions: {e}", file=sys.stderr)
        _score_distributions = {}

    return _score_distributions


def _load_embeddings() -> np.ndarray | None:
    """Load pre-computed training embeddings."""
    global _training_embeddings
    if _training_embeddings is not None:
        return _training_embeddings

    if not EMBEDDINGS_PATH.exists():
        return None

    try:
        _training_embeddings = np.load(EMBEDDINGS_PATH)
        print(f"[Benchmark] Loaded {_training_embeddings.shape[0]} training embeddings")
    except Exception as e:
        print(f"[Benchmark] Failed to load embeddings: {e}", file=sys.stderr)
        return None

    return _training_embeddings


def compute_percentile(score: float, criterion: str) -> int | None:
    """Compute the percentile rank for a score within a criterion.

    Returns an integer 0-100, or None if distributions are unavailable.
    """
    distributions = _load_distributions()
    if criterion not in distributions:
        return None

    values = distributions[criterion]
    if len(values) == 0:
        return None

    percentile = float(np.sum(values <= score)) / len(values) * 100
    return int(round(percentile))


def compute_all_percentiles(scores: dict[str, float]) -> dict[str, int | None]:
    """Compute percentiles for all criteria."""
    return {criterion: compute_percentile(score, criterion) for criterion, score in scores.items()}


def find_similar_essays(
    essay_embedding: np.ndarray,
    top_k: int = 3,
) -> list[dict]:
    """Find the most similar essays from the training set.

    Returns a list of dicts with {index, similarity} for the top-k matches.
    Returns empty list if training embeddings are unavailable.
    """
    training_embeddings = _load_embeddings()
    if training_embeddings is None:
        return []

    try:
        # Normalize for cosine similarity
        essay_norm = essay_embedding / (np.linalg.norm(essay_embedding) + 1e-8)
        training_norms = training_embeddings / (
            np.linalg.norm(training_embeddings, axis=1, keepdims=True) + 1e-8
        )

        similarities = training_norms @ essay_norm
        top_indices = np.argsort(similarities)[::-1][:top_k]

        results = []
        for idx in top_indices:
            results.append({
                "index": int(idx),
                "similarity": float(similarities[idx]),
            })

        return results

    except Exception as e:
        print(f"[Benchmark] Similar essay search failed: {e}", file=sys.stderr)
        return []


def get_benchmark_data(scores: dict[str, float], essay_embedding: np.ndarray | None = None) -> dict:
    """Get full benchmarking data for an essay.

    Returns percentiles and similar essays (if available).
    """
    percentiles = compute_all_percentiles(scores)
    similar = find_similar_essays(essay_embedding) if essay_embedding is not None else []

    # Compute overall percentile as weighted average
    valid_percentiles = [p for p in percentiles.values() if p is not None]
    overall_percentile = int(round(np.mean(valid_percentiles))) if valid_percentiles else None

    return {
        "percentiles": percentiles,
        "overall_percentile": overall_percentile,
        "similar_essays": similar,
        "distributions_available": bool(_load_distributions()),
        "embeddings_available": _load_embeddings() is not None,
    }

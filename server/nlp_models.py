"""Lazy-loaded NLP model singletons for sentence embedding and similarity.

All models are loaded on first use and cached for the lifetime of the process.
Thread-safe via module-level locks.
"""

from __future__ import annotations

import threading
from typing import Optional

import numpy as np

_lock = threading.Lock()
_sentence_model = None
_sentence_model_loaded = False


def _load_sentence_model():
    """Load MiniLM-L6-v2 sentence transformer. ~80 MB download, ~300 MB VRAM."""
    global _sentence_model, _sentence_model_loaded
    if _sentence_model_loaded:
        return _sentence_model

    with _lock:
        if _sentence_model_loaded:
            return _sentence_model

        try:
            from sentence_transformers import SentenceTransformer
            _sentence_model = SentenceTransformer("all-MiniLM-L6-v2")
            print("[NLP Models] Loaded all-MiniLM-L6-v2 sentence transformer")
        except Exception as e:
            print(f"[NLP Models] Could not load sentence transformer: {e}")
            _sentence_model = None

        _sentence_model_loaded = True
        return _sentence_model


def get_sentence_model():
    """Return the cached sentence transformer model or None if unavailable."""
    return _load_sentence_model()


def encode_sentences(texts: list[str]) -> Optional[np.ndarray]:
    """Encode a list of sentences into embeddings using MiniLM.

    Returns an (N, D) numpy array or None if the model is unavailable.
    """
    model = get_sentence_model()
    if model is None or not texts:
        return None

    try:
        embeddings = model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
        return embeddings
    except Exception as e:
        print(f"[NLP Models] Encoding error: {e}")
        return None


def cosine_similarity_pair(a: np.ndarray, b: np.ndarray) -> float:
    """Compute cosine similarity between two vectors."""
    dot = float(np.dot(a, b))
    norm_a = float(np.linalg.norm(a))
    norm_b = float(np.linalg.norm(b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def cosine_similarity_consecutive(embeddings: np.ndarray) -> list[float]:
    """Compute cosine similarity between each consecutive pair of sentence embeddings.

    Returns a list of (N-1) similarity scores.
    """
    if embeddings is None or len(embeddings) < 2:
        return []

    similarities = []
    for i in range(len(embeddings) - 1):
        sim = cosine_similarity_pair(embeddings[i], embeddings[i + 1])
        similarities.append(sim)
    return similarities


def pairwise_similarity_above_threshold(
    embeddings: np.ndarray, threshold: float = 0.85
) -> int:
    """Count the number of sentence pairs with cosine similarity above the threshold.

    Used to detect repetitive sentences.
    """
    if embeddings is None or len(embeddings) < 2:
        return 0

    count = 0
    n = len(embeddings)
    for i in range(n):
        for j in range(i + 1, n):
            sim = cosine_similarity_pair(embeddings[i], embeddings[j])
            if sim >= threshold:
                count += 1
    return count


def compute_essay_embedding(text: str) -> Optional[np.ndarray]:
    """Compute a single embedding for an entire essay text."""
    model = get_sentence_model()
    if model is None or not text.strip():
        return None

    try:
        embedding = model.encode([text], convert_to_numpy=True, show_progress_bar=False)
        return embedding[0]
    except Exception as e:
        print(f"[NLP Models] Essay embedding error: {e}")
        return None

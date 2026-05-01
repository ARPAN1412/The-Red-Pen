"""Pre-compute essay embeddings and score distributions for benchmarking.

This script generates:
1. Training set embeddings using MiniLM (for similar essay retrieval)
2. Score distributions per criterion (for percentile ranking)

Run this after training data is prepared:
  python training/precompute_embeddings.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
    sys.path.insert(0, str(PROJECT_ROOT / "server"))

DATA_PATH = PROJECT_ROOT / "training" / "data" / "essay_training_processed.csv"
EMBEDDINGS_PATH = PROJECT_ROOT / "models" / "training_embeddings.npy"
DISTRIBUTIONS_PATH = PROJECT_ROOT / "models" / "score_distributions.npz"

CRITERIA = ["structure", "clarity", "argument", "grammar"]


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Processed dataset not found at {DATA_PATH}.\n"
            "Run 'npm run preprocess' first."
        )

    df = pd.read_csv(DATA_PATH)
    essays = df["essay"].dropna().tolist()
    print(f"Loaded {len(essays)} essays for embedding")

    # Generate embeddings using MiniLM
    print("Loading MiniLM model...")
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("all-MiniLM-L6-v2")

        print("Encoding essays (this may take a few minutes)...")
        embeddings = model.encode(
            essays,
            show_progress_bar=True,
            batch_size=32,
            convert_to_numpy=True,
        )

        EMBEDDINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        np.save(EMBEDDINGS_PATH, embeddings)
        print(f"Saved embeddings to {EMBEDDINGS_PATH} ({embeddings.shape})")
    except Exception as e:
        print(f"WARNING: Could not generate embeddings: {e}")
        print("Similar essay retrieval will not be available.")

    # Generate score distributions
    distributions = {}
    for criterion in CRITERIA:
        values = pd.to_numeric(df[criterion], errors="coerce").dropna().values
        if len(values) > 0:
            distributions[criterion] = values.astype(np.float32)
            print(f"  {criterion}: {len(values)} scores, mean={values.mean():.2f}, std={values.std():.2f}")

    if distributions:
        DISTRIBUTIONS_PATH.parent.mkdir(parents=True, exist_ok=True)
        np.savez(DISTRIBUTIONS_PATH, **distributions)
        print(f"Saved score distributions to {DISTRIBUTIONS_PATH}")

    print("\nDone! Benchmarking data is ready.")


if __name__ == "__main__":
    main()

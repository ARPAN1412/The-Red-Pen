"""Ensemble scorer combining XGBoost hand-crafted features with DistilBERT embeddings.

Falls back gracefully to XGBoost-only if the DistilBERT model is unavailable.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

try:
    import joblib
except ImportError:
    joblib = None

DISTILBERT_MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "distilbert_essay_scorer"
ENSEMBLE_WEIGHTS_PATH = Path(__file__).resolve().parents[1] / "models" / "ensemble_weights.pkl"

CRITERIA = ["structure", "clarity", "argument", "grammar"]


class EnsembleScorer:
    """XGBoost + DistilBERT → Ridge meta-learner ensemble.

    If the DistilBERT model or ensemble weights don't exist,
    falls back to XGBoost-only predictions.
    """

    def __init__(self):
        self._distilbert_model = None
        self._tokenizer = None
        self._meta_learner = None
        self._available = False
        self._load()

    def _load(self) -> None:
        """Attempt to load DistilBERT model and ensemble weights."""
        if not DISTILBERT_MODEL_PATH.exists():
            print("[Ensemble] DistilBERT model not found — using XGBoost-only mode", file=sys.stderr)
            return

        try:
            import torch
            from transformers import DistilBertModel, DistilBertTokenizer

            self._tokenizer = DistilBertTokenizer.from_pretrained(str(DISTILBERT_MODEL_PATH))

            # Load model architecture + weights
            model_pt = DISTILBERT_MODEL_PATH / "model.pt"
            if not model_pt.exists():
                print("[Ensemble] model.pt not found — using XGBoost-only mode", file=sys.stderr)
                return

            # Import the training architecture
            sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training"))
            try:
                from finetune_distilbert import MultiTaskEssayScorer
                self._distilbert_model = MultiTaskEssayScorer()
                self._distilbert_model.load_state_dict(torch.load(model_pt, map_location="cpu"))
                self._distilbert_model.eval()
            except Exception as e:
                print(f"[Ensemble] Failed to load DistilBERT: {e}", file=sys.stderr)
                return

            # Load meta-learner weights
            if ENSEMBLE_WEIGHTS_PATH.exists() and joblib is not None:
                try:
                    self._meta_learner = joblib.load(ENSEMBLE_WEIGHTS_PATH)
                except Exception as e:
                    print(f"[Ensemble] Failed to load meta-learner: {e}", file=sys.stderr)

            self._available = True
            print("[Ensemble] DistilBERT + Ridge meta-learner loaded successfully")

        except ImportError as e:
            print(f"[Ensemble] Missing dependency: {e}", file=sys.stderr)

    @property
    def is_available(self) -> bool:
        return self._available

    def predict_distilbert(self, essay: str) -> dict[str, float] | None:
        """Get DistilBERT predictions for a single essay."""
        if not self._available or self._distilbert_model is None:
            return None

        try:
            import torch

            encoding = self._tokenizer(
                essay,
                max_length=512,
                padding="max_length",
                truncation=True,
                return_tensors="pt",
            )

            with torch.no_grad():
                predictions = self._distilbert_model(
                    encoding["input_ids"],
                    encoding["attention_mask"],
                )

            scores = predictions.squeeze(0).cpu().numpy()
            return {criterion: float(scores[i]) for i, criterion in enumerate(CRITERIA)}

        except Exception as e:
            print(f"[Ensemble] DistilBERT inference failed: {e}", file=sys.stderr)
            return None

    def ensemble_predict(
        self,
        xgboost_scores: dict[str, float],
        essay: str,
    ) -> dict[str, float]:
        """Combine XGBoost and DistilBERT predictions.

        If DistilBERT is unavailable, returns XGBoost scores unchanged.
        If meta-learner is unavailable, returns simple average.
        """
        distilbert_scores = self.predict_distilbert(essay)

        if distilbert_scores is None:
            return xgboost_scores

        if self._meta_learner is not None:
            # Use trained Ridge meta-learner
            combined = {}
            for criterion in CRITERIA:
                xgb = xgboost_scores.get(criterion, 5.0)
                bert = distilbert_scores.get(criterion, 5.0)
                features = np.array([[xgb, bert]])
                try:
                    combined[criterion] = float(self._meta_learner[criterion].predict(features)[0])
                except Exception:
                    combined[criterion] = (xgb + bert) / 2
            return combined

        # Simple average fallback
        combined = {}
        for criterion in CRITERIA:
            xgb = xgboost_scores.get(criterion, 5.0)
            bert = distilbert_scores.get(criterion, 5.0)
            combined[criterion] = (xgb * 0.6 + bert * 0.4)  # XGBoost weighted slightly higher

        return combined


# Module-level singleton
_ensemble_scorer: EnsembleScorer | None = None


def get_ensemble_scorer() -> EnsembleScorer:
    """Get or create the singleton ensemble scorer."""
    global _ensemble_scorer
    if _ensemble_scorer is None:
        _ensemble_scorer = EnsembleScorer()
    return _ensemble_scorer

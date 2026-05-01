from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable


@dataclass
class WeightedFeatureRegressor:
    weights: dict[str, float]
    bias: float
    min_score: float = 1.0
    max_score: float = 10.0
    feature_columns: list[str] = field(default_factory=list)

    def predict_one(self, feature_map: dict[str, float]) -> float:
        score = self.bias
        for name, weight in self.weights.items():
            score += weight * float(feature_map.get(name, 0.0))
        return float(max(self.min_score, min(self.max_score, score)))

    def predict(self, rows: Iterable) -> list[float]:
        if hasattr(rows, "to_dict"):
            records = rows.to_dict(orient="records")
        else:
            records = list(rows)

        predictions: list[float] = []
        for record in records:
            if isinstance(record, dict):
                feature_map = record
            else:
                feature_map = dict(zip(self.feature_columns, record))
            predictions.append(self.predict_one(feature_map))
        return predictions


def build_demo_bundle(feature_columns: list[str]) -> dict:
    return {
        "criteria_models": {
            "structure": WeightedFeatureRegressor(
                bias=3.7,
                weights={
                    "num_paragraphs": 0.55,
                    "has_conclusion": 0.9,
                    "avg_paragraph_length": 0.012,
                    "transition_word_count": 0.08,
                    "evidence_phrase_count": 0.12,
                    "sentence_length_variance": 0.008,
                    "grammar_errors_per_100_words": -0.03,
                },
                feature_columns=feature_columns,
            ),
            "clarity": WeightedFeatureRegressor(
                bias=2.8,
                weights={
                    "flesch_reading_ease": 0.035,
                    "type_token_ratio": 2.2,
                    "lexical_density": 2.0,
                    "avg_word_length": -0.2,
                    "passive_voice_ratio": -1.3,
                    "transition_word_count": 0.05,
                    "grammar_errors_per_100_words": -0.04,
                },
                feature_columns=feature_columns,
            ),
            "argument": WeightedFeatureRegressor(
                bias=3.0,
                weights={
                    "claim_word_count": 0.35,
                    "evidence_phrase_count": 0.75,
                    "named_entity_count": 0.08,
                    "num_unique_arguments": 0.12,
                    "num_paragraphs": 0.18,
                    "type_token_ratio": 1.2,
                },
                feature_columns=feature_columns,
            ),
            "grammar": WeightedFeatureRegressor(
                bias=8.6,
                weights={
                    "grammar_errors_per_100_words": -0.22,
                    "spelling_errors": -0.28,
                    "punctuation_errors": -0.2,
                    "passive_voice_ratio": -0.4,
                    "flesch_kincaid_grade": -0.06,
                },
                feature_columns=feature_columns,
            ),
            # ---------- New criteria (v2.0) ----------
            "cohesion": WeightedFeatureRegressor(
                bias=4.0,
                weights={
                    "discourse_coherence_score": 5.0,
                    "min_sentence_similarity": 1.5,
                    "transition_word_count": 0.15,
                    "topic_drift_score": -3.0,
                    "repetitive_sentence_count": -0.5,
                    "unclear_anaphora_count": -0.3,
                    "tone_consistency_score": 1.5,
                },
                feature_columns=feature_columns,
            ),
            "originality": WeightedFeatureRegressor(
                bias=7.5,
                weights={
                    "cliche_count": -0.5,
                    "cliche_density": -2.0,
                    "lexical_sophistication": 3.0,
                    "awl_coverage": 2.0,
                    "type_token_ratio": 2.5,
                    "rhetorical_question_count": 0.3,
                    "anaphora_device_count": 0.2,
                    "word_concreteness_score": -0.3,
                },
                feature_columns=feature_columns,
            ),
            "conciseness": WeightedFeatureRegressor(
                bias=6.0,
                weights={
                    "content_word_ratio": 4.0,
                    "redundant_phrase_count": -0.6,
                    "hedge_word_count": -0.15,
                    "avg_sentence_length": -0.05,
                    "sentence_variety_score": 1.5,
                    "confident_claim_ratio": 1.0,
                },
                feature_columns=feature_columns,
            ),
        },
        "feature_columns": feature_columns,
        "metadata": {
            "mode": "demo",
            "estimator": "weighted-feature-regressor",
        },
    }

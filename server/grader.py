from __future__ import annotations

import os
import pickle
import sys
from pathlib import Path

try:
    import joblib
except Exception:  # pragma: no cover - optional dependency fallback
    joblib = None

try:
    import pandas as pd
except Exception:  # pragma: no cover - optional dependency fallback
    pd = None

from features import ALL_FEATURE_COLUMNS, FEATURE_COLUMNS, extract_features
from model_bundle import build_demo_bundle

CRITERIA = ("structure", "clarity", "argument", "grammar")
NEW_CRITERIA = ("cohesion", "originality", "conciseness")
ALL_CRITERIA = CRITERIA + NEW_CRITERIA

_MODEL_BUNDLE = None


def _log_model_load_error(loader: str, error: Exception) -> None:
    print(f"[ModelLoadError:{loader}] {type(error).__name__}: {error}", file=sys.stderr)


def _default_model_path() -> Path:
    return Path(__file__).resolve().parents[1] / "models" / "essay_grader_models.pkl"


def _resolve_model_path() -> Path:
    return Path(os.getenv("ESSAY_GRADER_MODEL_PATH", _default_model_path()))


def _coerce_bundle(raw_bundle) -> dict:
    if isinstance(raw_bundle, dict) and "criteria_models" in raw_bundle:
        return raw_bundle

    if isinstance(raw_bundle, dict):
        return {
            "criteria_models": raw_bundle,
            "feature_columns": FEATURE_COLUMNS,
            "metadata": {"mode": "trained", "estimator": "legacy-dict"},
        }

    raise ValueError("Unsupported model bundle format")


def load_model_bundle(force_reload: bool = False) -> dict:
    global _MODEL_BUNDLE
    if _MODEL_BUNDLE is not None and not force_reload:
        return _MODEL_BUNDLE

    model_path = _resolve_model_path()
    if model_path.exists():
        if joblib is not None:
            try:
                _MODEL_BUNDLE = _coerce_bundle(joblib.load(model_path))
                return _MODEL_BUNDLE
            except Exception as error:
                _log_model_load_error("joblib", error)

        try:
            with model_path.open("rb") as handle:
                _MODEL_BUNDLE = _coerce_bundle(pickle.load(handle))
                return _MODEL_BUNDLE
        except Exception as error:
            _log_model_load_error("pickle", error)

    _MODEL_BUNDLE = build_demo_bundle(FEATURE_COLUMNS)
    return _MODEL_BUNDLE


def model_status() -> dict[str, object]:
    bundle = load_model_bundle()
    model_path = _resolve_model_path()
    metadata = bundle.get("metadata", {})
    return {
        "ready": True,
        "mode": metadata.get("mode", "demo"),
        "estimator": metadata.get("estimator", "unknown"),
        "path": str(model_path),
        "exists_on_disk": model_path.exists(),
    }


def _predict_score(model, feature_map: dict[str, float], feature_columns: list[str]) -> float:
    if hasattr(model, "predict_one"):
        return float(model.predict_one(feature_map))

    if pd is not None:
        frame = pd.DataFrame([{column: feature_map.get(column, 0.0) for column in feature_columns}])
        return float(model.predict(frame)[0])

    row = [[feature_map.get(column, 0.0) for column in feature_columns]]
    return float(model.predict(row)[0])


def _clamp_score(score: float) -> float:
    return round(max(1.0, min(10.0, float(score))), 1)


def _letter_grade(overall_score: float) -> str:
    if overall_score >= 93:
        return "A"
    if overall_score >= 90:
        return "A-"
    if overall_score >= 87:
        return "B+"
    if overall_score >= 83:
        return "B"
    if overall_score >= 80:
        return "B-"
    if overall_score >= 77:
        return "C+"
    if overall_score >= 73:
        return "C"
    if overall_score >= 70:
        return "C-"
    if overall_score >= 67:
        return "D+"
    if overall_score >= 63:
        return "D"
    if overall_score >= 60:
        return "D-"
    return "F"


# ---------------------------------------------------------------------------
# Feedback generators — original 4 criteria
# ---------------------------------------------------------------------------

def _structure_feedback(score: float, features: dict[str, float]) -> str:
    if score >= 8:
        return "The essay has a clear beginning, middle, and end, and paragraphing supports the flow of ideas."
    if features["num_paragraphs"] < 3:
        return "Break the draft into clearer introduction, body, and conclusion paragraphs to strengthen organization."
    return "The structure is understandable, but stronger transitions and paragraph balance would make it easier to follow."


def _clarity_feedback(score: float, features: dict[str, float]) -> str:
    if score >= 8:
        return "The language is readable and precise, with a strong balance between sentence variety and control."
    if features["passive_voice_ratio"] > 0.25:
        return "Reduce passive constructions and tighten phrasing so the central ideas read more directly."
    return "Clarity is fair, but clearer transitions and slightly simpler sentence choices would improve readability."


def _argument_feedback(score: float, features: dict[str, float]) -> str:
    if score >= 8:
        return "Claims are supported with enough reasoning and evidence to create a persuasive line of argument."
    if features["evidence_phrase_count"] < 1:
        return "Add concrete examples or cited support so the essay does more than state opinions."
    return "The main position is present, but the reasoning would benefit from deeper explanation and stronger support."


def _grammar_feedback(score: float, features: dict[str, float]) -> str:
    if score >= 8:
        return "Grammar and mechanics are strong, with only limited issues affecting readability."
    if features["grammar_errors_per_100_words"] > 4:
        return "Sentence-level editing would help reduce grammar and punctuation errors that currently distract from the ideas."
    return "The draft is mostly correct, but proofreading would remove smaller errors and improve polish."


# ---------------------------------------------------------------------------
# Feedback generators — new criteria (v2.0)
# ---------------------------------------------------------------------------

def _cohesion_feedback(score: float, features: dict[str, float]) -> str:
    if score >= 8:
        return "Sentences flow naturally with strong transitions and consistent topic focus throughout the essay."
    if features.get("topic_drift_score", 0) > 0.5:
        return "Some paragraphs drift from the main topic — tighten the focus to improve sentence-to-sentence flow."
    if features.get("unclear_anaphora_count", 0) > 2:
        return "Clarify pronoun references like 'this' and 'that' — vague references weaken cohesion."
    return "The essay holds together, but smoother transitions between sentences would strengthen cohesion."


def _originality_feedback(score: float, features: dict[str, float]) -> str:
    if score >= 8:
        return "The writing avoids clichés and uses fresh, precise language to express ideas."
    if features.get("cliche_count", 0) > 3:
        return "Replace overused phrases like 'in today's society' with more specific, original language."
    return "The ideas are present, but more unique phrasing and fewer stock expressions would raise originality."


def _conciseness_feedback(score: float, features: dict[str, float]) -> str:
    if score >= 8:
        return "The writing is efficient — every sentence contributes meaning without unnecessary padding."
    if features.get("redundant_phrase_count", 0) > 2:
        return "Trim wordy phrases ('in order to' → 'to', 'due to the fact that' → 'because') for sharper prose."
    if features.get("hedge_word_count", 0) > 5:
        return "Reduce hedging language ('might', 'could', 'perhaps') to make claims more direct and assertive."
    return "The essay is readable, but tightening sentences and removing filler words would improve conciseness."


def _feedback_for(criterion: str, score: float, features: dict[str, float]) -> str:
    feedback_map = {
        "structure": _structure_feedback,
        "clarity": _clarity_feedback,
        "argument": _argument_feedback,
        "grammar": _grammar_feedback,
        "cohesion": _cohesion_feedback,
        "originality": _originality_feedback,
        "conciseness": _conciseness_feedback,
    }
    fn = feedback_map.get(criterion, _grammar_feedback)
    return fn(score, features)


def _build_suggestions(scores: dict[str, float], features: dict[str, float]) -> list[str]:
    suggestions: list[str] = []

    if scores.get("structure", 10) < 7:
        suggestions.append("Separate the draft into distinct introduction, body, and conclusion paragraphs.")
    if features["transition_word_count"] < 2:
        suggestions.append("Add transition phrases to connect major points and improve the flow between paragraphs.")
    if scores.get("argument", 10) < 7:
        suggestions.append("Support the main claim with at least one specific example, source, or counterargument response.")
    if scores.get("clarity", 10) < 7:
        suggestions.append("Shorten a few longer sentences and replace vague wording with more precise language.")
    if scores.get("grammar", 10) < 7 or features["grammar_errors_per_100_words"] > 4:
        suggestions.append("Run a proofreading pass focused on punctuation, capitalization, and sentence-level grammar.")
    if scores.get("cohesion", 10) < 7:
        suggestions.append("Improve sentence-to-sentence flow by adding connecting words and clarifying pronoun references.")
    if scores.get("originality", 10) < 7:
        suggestions.append("Replace clichéd phrases with more specific, descriptive language that reflects your own voice.")
    if scores.get("conciseness", 10) < 7:
        suggestions.append("Cut filler words and wordy constructions to make each sentence more direct and impactful.")

    if not suggestions:
        suggestions.append("The draft is already strong overall; focus on refinement rather than major restructuring.")

    return suggestions[:6]


def _score_sentences(essay: str, feature_map: dict[str, float]) -> list[dict]:
    """Score each sentence for quality and identify weak ones."""
    import re
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", essay) if s.strip()]
    if not sentences:
        return []

    results = []
    for sent in sentences:
        # Simple quality heuristic per sentence
        words = sent.split()
        word_count = len(words)
        issues = []

        # Too long
        if word_count > 40:
            issues.append("Sentence is very long — consider splitting.")
        # Too short
        if word_count < 5 and not sent.endswith("?"):
            issues.append("Very short sentence — may lack substance.")
        # Starts with "There is/are"
        if re.match(r"^[Tt]here\s+(is|are|was|were)\b", sent):
            issues.append("Starts with 'There is/are' — consider a more direct opening.")
        # Passive voice
        if re.search(r"\b(?:was|were|is|are|been|being)\s+\w+(?:ed|en)\b", sent.lower()):
            issues.append("Contains passive voice — try active construction.")

        score = 10.0
        score -= len(issues) * 1.5
        score = max(1.0, score)

        results.append({
            "text": sent,
            "score": round(score, 1),
            "issues": issues,
            "is_weak": score < 6.0,
        })

    return results


def grade_essay(essay: str) -> dict[str, object]:
    bundle = load_model_bundle()
    feature_columns = bundle.get("feature_columns", FEATURE_COLUMNS)
    feature_map = extract_features(essay)
    raw_scores: dict[str, float] = {}
    payload: dict[str, object] = {
        "word_count": int(feature_map["word_count"]),
        "model_mode": bundle.get("metadata", {}).get("mode", "demo"),
    }

    # Score original 4 criteria
    for criterion in CRITERIA:
        model = bundle["criteria_models"].get(criterion)
        if model is not None:
            score = _clamp_score(_predict_score(model, feature_map, feature_columns))
        else:
            score = 5.0
        raw_scores[criterion] = score
        payload[criterion] = {
            "score": score,
            "feedback": _feedback_for(criterion, score, feature_map),
        }

    # Score new criteria (v2.0)
    for criterion in NEW_CRITERIA:
        model = bundle["criteria_models"].get(criterion)
        if model is not None:
            score = _clamp_score(_predict_score(model, feature_map, feature_columns))
        else:
            score = 5.0
        raw_scores[criterion] = score
        payload[criterion] = {
            "score": score,
            "feedback": _feedback_for(criterion, score, feature_map),
        }

    # Overall score (weighted: original 4 at 70%, new 3 at 30%)
    original_avg = sum(raw_scores[c] for c in CRITERIA) / len(CRITERIA)
    new_avg = sum(raw_scores[c] for c in NEW_CRITERIA) / len(NEW_CRITERIA) if NEW_CRITERIA else original_avg
    overall = round(((original_avg * 0.7 + new_avg * 0.3) / 10) * 100)
    payload["overall"] = overall
    payload["grade"] = _letter_grade(overall)
    payload["suggestions"] = _build_suggestions(raw_scores, feature_map)

    # Argument mining — sentence classifications
    try:
        import re
        sentence_texts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", essay) if s.strip()]
        from argument_miner import (
            classify_claim_strength,
            classify_sentences,
            compute_evidence_quality,
            detect_essay_type,
        )
        classified = classify_sentences(sentence_texts)
        claim_strength = classify_claim_strength(classified)
        evidence_quality = compute_evidence_quality(sentence_texts)
        essay_type = detect_essay_type(sentence_texts, feature_map)

        payload["sentence_classifications"] = classified
        payload["claim_strength_analysis"] = claim_strength
        payload["evidence_quality"] = evidence_quality
        payload["essay_type"] = essay_type
    except Exception:
        payload["sentence_classifications"] = []
        payload["claim_strength_analysis"] = []
        payload["evidence_quality"] = {}
        payload["essay_type"] = "unknown"

    # Sentence-level scoring + weak sentence detection
    sentence_scores = _score_sentences(essay, feature_map)
    payload["sentence_scores"] = sentence_scores
    payload["weak_sentences"] = [s for s in sentence_scores if s.get("is_weak")]

    # Rewrite preview for weakest sentence
    try:
        from rewriter import generate_rewrite_preview
        scores_list = [s["score"] for s in sentence_scores]
        texts_list = [s["text"] for s in sentence_scores]
        rewrite = generate_rewrite_preview(texts_list, scores_list)
        payload["rewrite_preview"] = rewrite
    except Exception:
        payload["rewrite_preview"] = None

    # Extended feature data for UI display
    payload["extended_features"] = {
        "discourse_coherence": round(feature_map.get("discourse_coherence_score", 0), 3),
        "topic_drift": round(feature_map.get("topic_drift_score", 0), 3),
        "awl_coverage": round(feature_map.get("awl_coverage", 0), 3),
        "lexical_sophistication": round(feature_map.get("lexical_sophistication", 0), 3),
        "tone_formality": round(feature_map.get("tone_formality_score", 0), 3),
        "tone_consistency": round(feature_map.get("tone_consistency_score", 0), 3),
        "cliche_count": int(feature_map.get("cliche_count", 0)),
        "hedge_count": int(feature_map.get("hedge_word_count", 0)),
        "redundant_phrases": int(feature_map.get("redundant_phrase_count", 0)),
        "collocation_errors": int(feature_map.get("collocation_error_count", 0)),
        "evidence_quality": round(feature_map.get("evidence_quality_score", 0), 1),
        "argumentation_depth": round(feature_map.get("argumentation_depth_score", 0), 1),
    }

    return payload

"""Tone and formality analysis using POS-based heuristics.

Formal language is characterised by higher ratios of nouns, prepositions,
adjectives, and articles. Informal language has more pronouns, adverbs,
interjections, and contractions. This module assigns a formality score to
each sentence and measures consistency across the essay.
"""

from __future__ import annotations

import re
from statistics import pvariance


# POS tags that lean formal (Penn Treebank tag set from spaCy)
_FORMAL_POS = {"NOUN", "ADP", "DET", "ADJ", "PROPN"}
# POS tags that lean informal
_INFORMAL_POS = {"PRON", "ADV", "INTJ", "AUX"}

# Informal markers (contractions, slang)
_CONTRACTION_PATTERN = re.compile(
    r"\b(?:can't|won't|don't|doesn't|isn't|aren't|wasn't|weren't|"
    r"haven't|hasn't|hadn't|wouldn't|couldn't|shouldn't|didn't|"
    r"i'm|you're|we're|they're|he's|she's|it's|"
    r"i've|you've|we've|they've|i'd|you'd|we'd|they'd|"
    r"i'll|you'll|we'll|they'll|"
    r"gonna|wanna|gotta|kinda|sorta|ain't|y'all|"
    r"lol|omg|btw|imo|tbh)\b",
    re.IGNORECASE,
)

# Formal markers
_FORMAL_PHRASES = [
    "furthermore", "moreover", "nevertheless", "consequently", "therefore",
    "thus", "hence", "notwithstanding", "whereas", "albeit", "henceforth",
    "subsequently", "aforementioned", "herein", "therein",
]


def compute_sentence_formality(sentence_text: str, sentence_doc=None) -> float:
    """Compute a formality score for a single sentence (0 = informal, 1 = formal).

    Uses POS ratios if spaCy doc is available, otherwise falls back to
    lexical heuristics.
    """
    if sentence_doc is not None and hasattr(sentence_doc, "__iter__"):
        tokens = list(sentence_doc)
        if tokens:
            formal_count = sum(1 for t in tokens if t.pos_ in _FORMAL_POS)
            informal_count = sum(1 for t in tokens if t.pos_ in _INFORMAL_POS)
            total = formal_count + informal_count
            if total > 0:
                pos_score = formal_count / total
            else:
                pos_score = 0.5
        else:
            pos_score = 0.5
    else:
        # Heuristic fallback without spaCy
        words = sentence_text.lower().split()
        if not words:
            return 0.5
        pos_score = 0.5  # default assumption

    # Adjust for contractions (penalise formality)
    contraction_count = len(_CONTRACTION_PATTERN.findall(sentence_text))
    contraction_penalty = min(contraction_count * 0.1, 0.3)

    # Adjust for formal phrases (boost formality)
    lower_text = sentence_text.lower()
    formal_phrase_count = sum(1 for phrase in _FORMAL_PHRASES if phrase in lower_text)
    formal_boost = min(formal_phrase_count * 0.1, 0.2)

    score = pos_score - contraction_penalty + formal_boost
    return max(0.0, min(1.0, score))


def compute_tone_analysis(
    sentence_texts: list[str], sentence_docs: list | None = None
) -> dict[str, float]:
    """Analyse formality and tone consistency across all sentences.

    Returns:
        tone_formality_score: Average formality (0=informal, 1=formal)
        tone_consistency_score: 1 − variance (high = consistent tone)
    """
    if not sentence_texts:
        return {
            "tone_formality_score": 0.5,
            "tone_consistency_score": 1.0,
        }

    scores: list[float] = []
    for i, text in enumerate(sentence_texts):
        doc = sentence_docs[i] if sentence_docs and i < len(sentence_docs) else None
        scores.append(compute_sentence_formality(text, doc))

    avg_formality = sum(scores) / len(scores)

    if len(scores) < 2:
        consistency = 1.0
    else:
        variance = pvariance(scores)
        # Normalise variance to 0-1 range (max possible variance is 0.25 for 0/1 values)
        consistency = max(0.0, 1.0 - (variance / 0.25))

    return {
        "tone_formality_score": round(avg_formality, 4),
        "tone_consistency_score": round(consistency, 4),
    }

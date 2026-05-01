"""Argument mining pipeline — sentence classification and analysis.

Classifies each sentence as Claim / Evidence / Rebuttal / Background using
keyword indicators and positional heuristics. Also computes claim strength,
evidence quality, argumentation depth, and essay type.
"""

from __future__ import annotations

import re

from word_lists import (
    ARGUMENTATIVE_KEYWORDS,
    CLAIM_INDICATORS,
    DESCRIPTIVE_KEYWORDS,
    EVIDENCE_INDICATORS,
    NARRATIVE_KEYWORDS,
    REBUTTAL_INDICATORS,
)


def _score_sentence(text: str, indicators: list[str]) -> float:
    """Score how well a sentence matches a list of indicator phrases."""
    lower = text.lower()
    return sum(1.0 for phrase in indicators if phrase in lower)


def classify_sentences(
    sentence_texts: list[str], doc=None
) -> list[dict]:
    """Classify each sentence as Claim / Evidence / Rebuttal / Background.

    Returns a list of dicts: [{text, label, confidence}]
    """
    if not sentence_texts:
        return []

    total = len(sentence_texts)
    results: list[dict] = []

    for i, text in enumerate(sentence_texts):
        claim_score = _score_sentence(text, CLAIM_INDICATORS)
        evidence_score = _score_sentence(text, EVIDENCE_INDICATORS)
        rebuttal_score = _score_sentence(text, REBUTTAL_INDICATORS)

        # Positional heuristics
        position_ratio = i / max(total - 1, 1)

        # First/last sentences are often thesis/conclusion (claims)
        if i == 0 or i == total - 1 or position_ratio < 0.15 or position_ratio > 0.85:
            claim_score += 0.5

        # Check for modal verbs and opinion markers
        lower = text.lower()
        if any(m in lower for m in ["should", "must", "ought", "need to", "have to"]):
            claim_score += 0.5

        # Check for numbers / statistics (evidence)
        if re.search(r"\b\d+(?:\.\d+)?%?\b", text):
            evidence_score += 0.5

        # Check for quotes (evidence)
        if '"' in text or '\u201c' in text:
            evidence_score += 0.5

        scores = {
            "Claim": claim_score,
            "Evidence": evidence_score,
            "Rebuttal": rebuttal_score,
        }

        max_label = max(scores, key=scores.get)
        max_score = scores[max_label]

        if max_score < 0.5:
            label = "Background"
            confidence = 0.5
        else:
            label = max_label
            total_score = sum(scores.values()) or 1.0
            confidence = min(0.95, max_score / total_score)

        results.append({
            "text": text,
            "label": label,
            "confidence": round(confidence, 2),
        })

    return results


def classify_claim_strength(
    classified_sentences: list[dict],
) -> list[dict]:
    """Assess each claim's strength based on nearby evidence.

    A claim is 'strong' if there is evidence within ±2 sentences,
    otherwise 'weak'.
    """
    results: list[dict] = []

    for i, sentence in enumerate(classified_sentences):
        if sentence["label"] != "Claim":
            continue

        # Look for evidence in nearby sentences
        has_nearby_evidence = False
        for j in range(max(0, i - 2), min(len(classified_sentences), i + 3)):
            if j != i and classified_sentences[j]["label"] == "Evidence":
                has_nearby_evidence = True
                break

        results.append({
            "text": sentence["text"],
            "strength": "strong" if has_nearby_evidence else "weak",
            "index": i,
        })

    return results


def compute_evidence_quality(
    sentence_texts: list[str], doc=None
) -> dict[str, float]:
    """Compute evidence quality metrics.

    Returns:
        named_source_count: Number of named sources (NER or capitalised phrases)
        citation_phrase_count: Count of citation/reference phrases
        direct_quote_count: Number of direct quotations
        evidence_quality_score: Composite score (0-10)
    """
    text = " ".join(sentence_texts)
    lower_text = text.lower()

    # Named sources via NER if available, else heuristic
    if doc is not None and hasattr(doc, "ents"):
        named_sources = len([ent for ent in doc.ents if ent.label_ in ("PERSON", "ORG")])
    else:
        named_sources = len(re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b", text))

    # Citation phrases
    citation_phrases = [
        "according to", "as stated by", "as reported by", "a study by",
        "researchers found", "experts say", "the report found",
    ]
    citation_count = sum(lower_text.count(p) for p in citation_phrases)

    # Direct quotes
    quote_count = text.count('"') // 2 + text.count('\u201c')

    # Composite score (0-10)
    raw = (named_sources * 1.5) + (citation_count * 2.0) + (quote_count * 1.0)
    score = min(10.0, max(1.0, 1.0 + raw))

    return {
        "named_source_count": float(named_sources),
        "citation_phrase_count": float(citation_count),
        "direct_quote_count": float(quote_count),
        "evidence_quality_score": round(score, 1),
    }


def compute_argumentation_depth(doc=None, sentence_texts: list[str] | None = None) -> float:
    """Compute argumentation depth via dependency parse tree depth.

    Uses spaCy doc if available, otherwise estimates from sentence complexity.
    Returns a score roughly in range 1-10.
    """
    if doc is not None and hasattr(doc, "sents"):
        depths: list[int] = []
        for sent in doc.sents:
            max_depth = 0
            for token in sent:
                depth = 0
                current = token
                while current.head != current:
                    depth += 1
                    current = current.head
                    if depth > 20:
                        break
                max_depth = max(max_depth, depth)
            depths.append(max_depth)

        if not depths:
            return 3.0

        avg_depth = sum(depths) / len(depths)
        # Map avg depth (typically 3-8 for essays) to 1-10 scale
        return round(max(1.0, min(10.0, avg_depth * 1.2)), 1)

    # Heuristic without spaCy: use sentence length and subordinate conjunctions
    if not sentence_texts:
        return 3.0

    subordinators = {"because", "although", "while", "whereas", "since",
                     "unless", "if", "when", "after", "before", "until",
                     "though", "even though", "so that", "in order to"}

    total_subordination = 0
    for sent in sentence_texts:
        lower = sent.lower()
        total_subordination += sum(1 for s in subordinators if s in lower)

    ratio = total_subordination / max(len(sentence_texts), 1)
    return round(max(1.0, min(10.0, 3.0 + ratio * 5.0)), 1)


def detect_essay_type(
    sentence_texts: list[str], feature_map: dict[str, float] | None = None
) -> str:
    """Detect essay type: argumentative / narrative / descriptive / expository.

    Uses keyword frequency and structural features.
    """
    all_text = " ".join(sentence_texts).lower()
    words = all_text.split()
    word_set = set(words)

    arg_score = len(word_set & ARGUMENTATIVE_KEYWORDS)
    nar_score = len(word_set & NARRATIVE_KEYWORDS)
    desc_score = len(word_set & DESCRIPTIVE_KEYWORDS)

    # Boost argumentative if many claim/evidence patterns
    arg_score += sum(1 for p in CLAIM_INDICATORS[:10] if p in all_text)
    arg_score += sum(1 for p in EVIDENCE_INDICATORS[:10] if p in all_text)
    arg_score += sum(1 for p in REBUTTAL_INDICATORS[:10] if p in all_text)

    # Boost narrative if past tense and first person
    if all_text.count(" i ") > 3:
        nar_score += 3

    scores = {
        "argumentative": arg_score,
        "narrative": nar_score,
        "descriptive": desc_score,
        "expository": max(1, len(sentence_texts) // 5),
    }

    return max(scores, key=scores.get)

"""Rule-based sentence rewriting engine.

Provides deterministic, offline rewrites for common writing weaknesses:
- Passive voice → active voice
- Hedge word removal
- Wordy phrase simplification
- Redundant construction tightening

Since the app is fully offline with no LLM, rewrites are modest but useful.
"""

from __future__ import annotations

import re

from word_lists import REDUNDANT_PHRASES


def _simplify_wordy_phrases(sentence: str) -> tuple[str, str | None]:
    """Replace wordy phrases with concise alternatives."""
    lower = sentence.lower()
    for wordy, concise in REDUNDANT_PHRASES.items():
        if wordy in lower:
            # Case-insensitive replacement preserving casing of first char
            pattern = re.compile(re.escape(wordy), re.IGNORECASE)
            result = pattern.sub(concise, sentence, count=1).strip()
            # Clean up double spaces
            result = re.sub(r"\s{2,}", " ", result)
            # Capitalise sentence start if needed
            if result and result[0].islower() and sentence[0].isupper():
                result = result[0].upper() + result[1:]
            return result, f"Simplified: '{wordy}' → '{concise}'"
    return sentence, None


def _reduce_hedges(sentence: str) -> tuple[str, str | None]:
    """Remove hedging / tentative language to make claims more direct."""
    hedge_patterns = [
        (r"\b[Ii]t (?:seems|appears) (?:that )?", ""),
        (r"\b[Ii]t (?:might|could|may) be (?:that )?", ""),
        (r"\b[Tt]o some extent,?\s*", ""),
        (r"\b[Pp]erhaps\s+", ""),
        (r"\b[Ss]omewhat\s+", ""),
        (r"\b[Ii]n some cases,?\s*", ""),
    ]

    for pattern, replacement in hedge_patterns:
        match = re.search(pattern, sentence)
        if match:
            result = re.sub(pattern, replacement, sentence, count=1).strip()
            result = re.sub(r"\s{2,}", " ", result)
            if result and result[0].islower():
                result = result[0].upper() + result[1:]
            return result, f"Removed hedge: '{match.group().strip()}'"

    return sentence, None


def _passive_to_active(sentence: str) -> tuple[str, str | None]:
    """Attempt to convert simple passive voice to active voice.

    This only handles the most straightforward patterns — full passive
    detection requires deep parsing.
    """
    # Pattern: "X was/were VERBed by Y" → "Y VERBed X"
    match = re.search(
        r"\b(\w[\w\s]*?)\s+(was|were|is|are|has been|have been)\s+(\w+ed)\s+by\s+(\w[\w\s]*?)([.!?]?)$",
        sentence,
        re.IGNORECASE,
    )
    if match:
        subject = match.group(4).strip()
        verb = match.group(3).strip()
        obj = match.group(1).strip()
        punct = match.group(5)

        # Convert past participle to simple past (basic heuristic)
        result = f"{subject} {verb} {obj}{punct}"
        if result[0].islower():
            result = result[0].upper() + result[1:]
        return result, "Converted passive voice to active voice"

    return sentence, None


def rewrite_sentence(sentence: str) -> dict:
    """Apply rewriting rules to a sentence and return the best improvement.

    Returns:
        {original, rewritten, rule_applied, was_changed}
    """
    # Try each rule in priority order
    rules = [
        _simplify_wordy_phrases,
        _reduce_hedges,
        _passive_to_active,
    ]

    for rule_fn in rules:
        rewritten, rule_name = rule_fn(sentence)
        if rule_name and rewritten != sentence:
            return {
                "original": sentence,
                "rewritten": rewritten,
                "rule_applied": rule_name,
                "was_changed": True,
            }

    return {
        "original": sentence,
        "rewritten": sentence,
        "rule_applied": None,
        "was_changed": False,
    }


def generate_rewrite_preview(
    sentence_texts: list[str],
    sentence_scores: list[float] | None = None,
) -> dict | None:
    """Find the weakest sentence and attempt a rewrite.

    If sentence_scores are provided, pick the lowest-scoring sentence.
    Otherwise, try each sentence and return the first successful rewrite.

    Returns:
        {original, rewritten, rule_applied, sentence_index} or None
    """
    if not sentence_texts:
        return None

    # If we have scores, sort by weakness
    if sentence_scores and len(sentence_scores) == len(sentence_texts):
        indexed = list(enumerate(sentence_scores))
        indexed.sort(key=lambda x: x[1])
        order = [idx for idx, _ in indexed]
    else:
        order = list(range(len(sentence_texts)))

    for idx in order:
        result = rewrite_sentence(sentence_texts[idx])
        if result["was_changed"]:
            return {
                "original": result["original"],
                "rewritten": result["rewritten"],
                "rule_applied": result["rule_applied"],
                "sentence_index": idx,
            }

    return None

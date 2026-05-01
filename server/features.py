from __future__ import annotations

import math
import os
import re
from statistics import pvariance
from typing import Iterable

try:
    import spacy
except Exception:  # pragma: no cover - optional dependency fallback
    spacy = None

try:
    import textstat
except Exception:  # pragma: no cover - optional dependency fallback
    textstat = None

try:
    import language_tool_python
except Exception:  # pragma: no cover - optional dependency fallback
    language_tool_python = None

try:
    from sklearn.decomposition import LatentDirichletAllocation
    from sklearn.feature_extraction.text import CountVectorizer
except Exception:  # pragma: no cover - optional dependency fallback
    LatentDirichletAllocation = None
    CountVectorizer = None

from word_lists import (
    AWL_WORDS,
    CLICHE_PHRASES,
    COLLOCATION_ERRORS,
    COMMON_WORDS,
    CONCRETENESS_RATINGS,
    CONFIDENT_MARKERS,
    HEDGE_PHRASES,
    HEDGE_WORDS,
    REDUNDANT_PHRASES,
)

# ---------------------------------------------------------------------------
# Original 24 features (backward-compatible with trained XGBoost models)
# ---------------------------------------------------------------------------
FEATURE_COLUMNS = [
    "word_count",
    "char_count",
    "num_paragraphs",
    "has_intro",
    "has_conclusion",
    "avg_paragraph_length",
    "num_sentences",
    "avg_sentence_length",
    "sentence_length_variance",
    "avg_word_length",
    "type_token_ratio",
    "lexical_density",
    "flesch_reading_ease",
    "flesch_kincaid_grade",
    "passive_voice_ratio",
    "transition_word_count",
    "claim_word_count",
    "evidence_phrase_count",
    "named_entity_count",
    "num_unique_arguments",
    "grammar_error_count",
    "grammar_errors_per_100_words",
    "spelling_errors",
    "punctuation_errors",
]

# ---------------------------------------------------------------------------
# Extended features (new NLP enhancements — not used by XGBoost, but by
# formula-based scoring and UI display)
# ---------------------------------------------------------------------------
EXTENDED_FEATURE_COLUMNS = [
    # Phase 1 — MiniLM coherence
    "discourse_coherence_score",
    "min_sentence_similarity",
    "sentence_similarity_std",
    "repetitive_sentence_count",
    # Phase 1 — Coreference & anaphora
    "unresolved_pronoun_count",
    "unclear_anaphora_count",
    # Phase 2 — Vocabulary & lexical
    "awl_coverage",
    "lexical_sophistication",
    "word_concreteness_score",
    "collocation_error_count",
    # Phase 2 — Sentence-level
    "sentence_variety_score",
    "hedge_word_count",
    "confident_claim_ratio",
    "rhetorical_question_count",
    "anaphora_device_count",
    # Phase 3 — Topic drift, originality, tone, conciseness
    "topic_drift_score",
    "cliche_count",
    "cliche_density",
    "tone_formality_score",
    "tone_consistency_score",
    "content_word_ratio",
    "redundant_phrase_count",
    # Phase 4 — Argument mining
    "claim_sentence_ratio",
    "evidence_sentence_ratio",
    "rebuttal_sentence_ratio",
    "strong_claim_ratio",
    "evidence_quality_score",
    "argumentation_depth_score",
]

ALL_FEATURE_COLUMNS = FEATURE_COLUMNS + EXTENDED_FEATURE_COLUMNS

TRANSITION_WORDS = {
    "additionally",
    "also",
    "consequently",
    "finally",
    "first",
    "furthermore",
    "however",
    "in conclusion",
    "in contrast",
    "moreover",
    "nevertheless",
    "next",
    "second",
    "similarly",
    "therefore",
    "third",
    "thus",
}

CLAIM_WORDS = {"argue", "believe", "because", "claim", "since", "therefore", "thus"}
EVIDENCE_PHRASES = ["according to", "for example", "for instance", "research shows"]
STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "has",
    "he",
    "in",
    "is",
    "it",
    "its",
    "of",
    "on",
    "that",
    "the",
    "to",
    "was",
    "were",
    "will",
    "with",
}

_nlp = None
_language_tool = None


def _load_nlp():
    global _nlp
    if _nlp is not None:
        return _nlp

    if spacy is None:
        return None

    for model_name in ("en_core_web_sm", "en_core_web_md"):
        try:
            _nlp = spacy.load(model_name)
            return _nlp
        except Exception:
            continue

    _nlp = spacy.blank("en")
    if "sentencizer" not in _nlp.pipe_names:
        _nlp.add_pipe("sentencizer")
    return _nlp


def _load_language_tool():
    global _language_tool
    if _language_tool is not None:
        return _language_tool

    if language_tool_python is None:
        return None

    if os.getenv("ESSAY_GRADER_ENABLE_LANG_TOOL") != "1" and not os.getenv("LANGUAGETOOL_HOME"):
        return None

    try:
        _language_tool = language_tool_python.LanguageTool("en-US")
    except Exception:
        _language_tool = None
    return _language_tool


def _sentence_split(text: str) -> list[str]:
    sentences = [segment.strip() for segment in re.split(r"(?<=[.!?])\s+", text) if segment.strip()]
    return sentences or ([text.strip()] if text.strip() else [])


def _word_tokens(text: str) -> list[str]:
    return re.findall(r"[A-Za-z']+", text)


def _paragraphs(text: str) -> list[str]:
    chunks = [chunk.strip() for chunk in re.split(r"\n\s*\n+", text.strip()) if chunk.strip()]
    return chunks or ([text.strip()] if text.strip() else [])


def _syllable_count(word: str) -> int:
    token = re.sub(r"[^a-z]", "", word.lower())
    if not token:
        return 0
    groups = re.findall(r"[aeiouy]+", token)
    count = len(groups)
    if token.endswith("e") and count > 1:
        count -= 1
    return max(count, 1)


def _manual_flesch(word_count: int, sentence_count: int, syllable_count: int) -> float:
    if word_count == 0 or sentence_count == 0:
        return 0.0
    return 206.835 - (1.015 * (word_count / sentence_count)) - (84.6 * (syllable_count / word_count))


def _manual_fk_grade(word_count: int, sentence_count: int, syllable_count: int) -> float:
    if word_count == 0 or sentence_count == 0:
        return 0.0
    return (0.39 * (word_count / sentence_count)) + (11.8 * (syllable_count / word_count)) - 15.59


def _readability_metrics(text: str, word_count: int, sentence_count: int, syllable_total: int) -> tuple[float, float]:
    if textstat is not None:
        try:
            return float(textstat.flesch_reading_ease(text)), float(textstat.flesch_kincaid_grade(text))
        except Exception:
            pass
    return _manual_flesch(word_count, sentence_count, syllable_total), _manual_fk_grade(
        word_count, sentence_count, syllable_total
    )


def _safe_mean(values: Iterable[float]) -> float:
    numbers = list(values)
    return float(sum(numbers) / len(numbers)) if numbers else 0.0


def _safe_variance(values: Iterable[float]) -> float:
    numbers = list(values)
    if len(numbers) < 2:
        return 0.0
    return float(pvariance(numbers))


def _passive_voice_ratio(text: str, doc) -> float:
    sentences = _sentence_split(text)
    if not sentences:
        return 0.0

    if doc is not None and any(token.dep_ for token in doc):
        passive_sentences = sum(1 for sentence in doc.sents if any(token.dep_ == "auxpass" for token in sentence))
        return passive_sentences / max(len(list(doc.sents)), 1)

    passive_patterns = re.findall(
        r"\b(?:was|were|is|are|been|being|be)\s+\w+(?:ed|en)\b",
        text.lower(),
    )
    return len(passive_patterns) / max(len(sentences), 1)


def _transition_word_count(text: str) -> int:
    lower_text = text.lower()
    return sum(lower_text.count(term) for term in TRANSITION_WORDS)


def _claim_word_count(lemmas: list[str]) -> int:
    return sum(1 for lemma in lemmas if lemma in CLAIM_WORDS)


def _named_entity_count(text: str, doc) -> int:
    if doc is not None and getattr(doc, "ents", None) is not None:
        return len(doc.ents)

    return len(re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b", text))


def _num_unique_arguments(text: str, doc, lemmas: list[str]) -> int:
    if doc is not None and any(token.dep_ for token in doc):
        arguments = {token.lemma_.lower() for token in doc if token.dep_ == "nsubj" and token.is_alpha}
        return len(arguments)

    proxies = {token for token in lemmas if token not in STOPWORDS and len(token) > 4}
    return min(len(proxies), max(1, len(_sentence_split(text))))


def _heuristic_grammar_issues(text: str, words: list[str]) -> dict[str, float]:
    sentence_starts = [sentence.strip()[:1] for sentence in _sentence_split(text) if sentence.strip()]
    lowercase_starts = sum(1 for start in sentence_starts if start and start.isalpha() and start.islower())
    repeated_punctuation = len(re.findall(r"[!?.,]{2,}", text))
    missing_terminal = 0 if text.strip().endswith((".", "!", "?")) or not text.strip() else 1
    spacing_issues = len(re.findall(r"\s{2,}", text))
    spelling_errors = sum(1 for word in words if len(word) > 15)

    grammar_error_count = lowercase_starts + repeated_punctuation + missing_terminal + spacing_issues + spelling_errors
    return {
        "grammar_error_count": float(grammar_error_count),
        "grammar_errors_per_100_words": float((grammar_error_count / max(len(words), 1)) * 100),
        "spelling_errors": float(spelling_errors),
        "punctuation_errors": float(repeated_punctuation + missing_terminal),
    }


def _language_tool_metrics(text: str, words: list[str]) -> dict[str, float]:
    tool = _load_language_tool()
    if tool is None:
        return _heuristic_grammar_issues(text, words)

    try:
        matches = tool.check(text)
    except Exception:
        return _heuristic_grammar_issues(text, words)

    spelling_errors = sum(1 for match in matches if "SPELL" in match.ruleId.upper())
    punctuation_errors = sum(1 for match in matches if "PUNCT" in match.ruleId.upper())
    return {
        "grammar_error_count": float(len(matches)),
        "grammar_errors_per_100_words": float((len(matches) / max(len(words), 1)) * 100),
        "spelling_errors": float(spelling_errors),
        "punctuation_errors": float(punctuation_errors),
    }


# ---------------------------------------------------------------------------
# Extended feature extractors (Phases 1-4)
# ---------------------------------------------------------------------------

def _coherence_features(sentence_texts: list[str]) -> dict[str, float]:
    """Phase 1: MiniLM-based discourse coherence features."""
    try:
        from nlp_models import (
            cosine_similarity_consecutive,
            encode_sentences,
            pairwise_similarity_above_threshold,
        )
    except Exception:
        return {
            "discourse_coherence_score": 0.0,
            "min_sentence_similarity": 0.0,
            "sentence_similarity_std": 0.0,
            "repetitive_sentence_count": 0.0,
        }

    embeddings = encode_sentences(sentence_texts)
    if embeddings is None or len(sentence_texts) < 2:
        return {
            "discourse_coherence_score": 0.0,
            "min_sentence_similarity": 0.0,
            "sentence_similarity_std": 0.0,
            "repetitive_sentence_count": 0.0,
        }

    consecutive_sims = cosine_similarity_consecutive(embeddings)
    repetitive = pairwise_similarity_above_threshold(embeddings, threshold=0.85)

    return {
        "discourse_coherence_score": _safe_mean(consecutive_sims),
        "min_sentence_similarity": min(consecutive_sims) if consecutive_sims else 0.0,
        "sentence_similarity_std": float(pvariance(consecutive_sims)) ** 0.5 if len(consecutive_sims) > 1 else 0.0,
        "repetitive_sentence_count": float(repetitive),
    }


def _anaphora_features(sentence_texts: list[str], doc) -> dict[str, float]:
    """Phase 1: Coreference / anaphora detection."""
    unclear_pronouns = {"this", "that", "it", "these", "those", "which"}
    unresolved = 0
    unclear_anaphora = 0

    for i, sent in enumerate(sentence_texts):
        words = sent.lower().split()
        if not words:
            continue

        # Check if sentence starts with unclear pronoun
        first_word = re.sub(r"[^a-z]", "", words[0])
        if first_word in unclear_pronouns:
            # Check if previous sentence has a clear noun antecedent
            if i > 0:
                prev_words = sentence_texts[i - 1].split()
                has_noun = any(w[0].isupper() and len(w) > 1 for w in prev_words if w.isalpha())
                if not has_noun:
                    unclear_anaphora += 1
            else:
                unclear_anaphora += 1

        # Count all unclear pronouns in the sentence
        for word in words:
            clean = re.sub(r"[^a-z]", "", word)
            if clean in unclear_pronouns:
                unresolved += 1

    return {
        "unresolved_pronoun_count": float(unresolved),
        "unclear_anaphora_count": float(unclear_anaphora),
    }


def _vocabulary_features(alpha_words: list[str], lemmas: list[str]) -> dict[str, float]:
    """Phase 2: AWL, lexical sophistication, concreteness, collocations."""
    lower_lemmas = [w.lower() for w in lemmas]
    lower_words = [w.lower() for w in alpha_words]

    # AWL coverage
    awl_count = sum(1 for w in lower_lemmas if w in AWL_WORDS)
    awl_coverage = awl_count / max(len(lower_lemmas), 1)

    # Lexical sophistication (words NOT in common 3000)
    rare_count = sum(1 for w in lower_words if w not in COMMON_WORDS and len(w) > 2)
    lexical_sophistication = rare_count / max(len(lower_words), 1)

    # Word concreteness
    rated_words = [CONCRETENESS_RATINGS[w] for w in lower_words if w in CONCRETENESS_RATINGS]
    concreteness = _safe_mean(rated_words) if rated_words else 3.0

    # Collocation errors
    text_lower = " ".join(lower_words)
    collocation_errors = sum(1 for error in COLLOCATION_ERRORS if error in text_lower)

    return {
        "awl_coverage": round(awl_coverage, 4),
        "lexical_sophistication": round(lexical_sophistication, 4),
        "word_concreteness_score": round(concreteness, 2),
        "collocation_error_count": float(collocation_errors),
    }


def _sentence_level_features(sentence_texts: list[str], doc) -> dict[str, float]:
    """Phase 2: Sentence variety, hedges, rhetorical devices."""
    if not sentence_texts:
        return {
            "sentence_variety_score": 0.0,
            "hedge_word_count": 0.0,
            "confident_claim_ratio": 0.0,
            "rhetorical_question_count": 0.0,
            "anaphora_device_count": 0.0,
        }

    # Sentence variety via dependency parse depth
    if doc is not None and hasattr(doc, "sents"):
        depths = []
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

        if depths:
            simple = sum(1 for d in depths if d <= 3)
            compound = sum(1 for d in depths if 4 <= d <= 6)
            complex_s = sum(1 for d in depths if d > 6)
            total = len(depths)
            variety = 1.0 - abs(simple / total - 1 / 3) - abs(compound / total - 1 / 3) - abs(complex_s / total - 1 / 3)
            sentence_variety = max(0.0, min(1.0, variety))
        else:
            sentence_variety = 0.5
    else:
        # Heuristic: variety from sentence length distribution
        lengths = [len(s.split()) for s in sentence_texts]
        if len(lengths) > 1:
            cv = (pvariance(lengths) ** 0.5) / max(_safe_mean(lengths), 1)
            sentence_variety = min(1.0, cv)
        else:
            sentence_variety = 0.5

    # Hedge detection
    all_text_lower = " ".join(sentence_texts).lower()
    hedge_count = sum(1 for w in all_text_lower.split() if w in HEDGE_WORDS)
    hedge_count += sum(1 for phrase in HEDGE_PHRASES if phrase in all_text_lower)

    # Confident claims
    confident_count = sum(1 for w in all_text_lower.split() if w in CONFIDENT_MARKERS)
    total_stance = hedge_count + confident_count
    confident_ratio = confident_count / max(total_stance, 1)

    # Rhetorical questions
    rhetorical = 0
    for i, sent in enumerate(sentence_texts):
        if sent.strip().endswith("?"):
            # Heuristic: if next sentence doesn't start with answer-like word, it's rhetorical
            if i + 1 < len(sentence_texts):
                next_start = sentence_texts[i + 1].strip().split()[0].lower() if sentence_texts[i + 1].strip() else ""
                if next_start not in ("yes", "no", "it", "the", "this", "that", "because"):
                    rhetorical += 1
            else:
                rhetorical += 1

    # Anaphora (literary device: repeated sentence starts)
    anaphora_count = 0
    for i in range(1, len(sentence_texts)):
        prev_start = sentence_texts[i - 1].split()[:2]
        curr_start = sentence_texts[i].split()[:2]
        if prev_start and curr_start and prev_start[0].lower() == curr_start[0].lower():
            anaphora_count += 1

    return {
        "sentence_variety_score": round(sentence_variety, 4),
        "hedge_word_count": float(hedge_count),
        "confident_claim_ratio": round(confident_ratio, 4),
        "rhetorical_question_count": float(rhetorical),
        "anaphora_device_count": float(anaphora_count),
    }


def _topic_drift_features(paragraphs: list[str]) -> dict[str, float]:
    """Phase 3: LDA-based topic drift detection."""
    if LatentDirichletAllocation is None or CountVectorizer is None or len(paragraphs) < 2:
        return {"topic_drift_score": 0.0}

    try:
        vectorizer = CountVectorizer(max_features=200, stop_words="english")
        dtm = vectorizer.fit_transform(paragraphs)

        if dtm.shape[1] < 2:
            return {"topic_drift_score": 0.0}

        n_topics = min(3, len(paragraphs))
        lda = LatentDirichletAllocation(n_components=n_topics, random_state=42, max_iter=10)
        topic_distributions = lda.fit_transform(dtm)

        # Dominant topic of the whole essay
        essay_topic = topic_distributions.mean(axis=0)

        # KL divergence of each paragraph from the essay-level distribution
        import numpy as np
        drifts = []
        for para_dist in topic_distributions:
            # Add small epsilon to avoid log(0)
            p = para_dist + 1e-10
            q = essay_topic + 1e-10
            p = p / p.sum()
            q = q / q.sum()
            kl = float(np.sum(p * np.log(p / q)))
            drifts.append(kl)

        return {"topic_drift_score": round(max(drifts) if drifts else 0.0, 4)}

    except Exception:
        return {"topic_drift_score": 0.0}


def _originality_features(text: str, alpha_words: list[str]) -> dict[str, float]:
    """Phase 3: Cliché detection for originality scoring."""
    lower_text = text.lower()
    cliche_count = sum(1 for phrase in CLICHE_PHRASES if phrase in lower_text)
    word_count = max(len(alpha_words), 1)
    cliche_density = (cliche_count / word_count) * 100

    return {
        "cliche_count": float(cliche_count),
        "cliche_density": round(cliche_density, 4),
    }


def _conciseness_features(text: str, alpha_words: list[str], content_words: list[str]) -> dict[str, float]:
    """Phase 3: Content word ratio and redundant phrase detection."""
    content_ratio = len(content_words) / max(len(alpha_words), 1)

    lower_text = text.lower()
    redundant_count = sum(1 for phrase in REDUNDANT_PHRASES if phrase in lower_text)

    return {
        "content_word_ratio": round(content_ratio, 4),
        "redundant_phrase_count": float(redundant_count),
    }


def _argument_mining_features(sentence_texts: list[str], doc) -> dict[str, float]:
    """Phase 4: Sentence classification ratios and evidence quality."""
    try:
        from argument_miner import (
            classify_claim_strength,
            classify_sentences,
            compute_argumentation_depth,
            compute_evidence_quality,
        )
    except Exception:
        return {
            "claim_sentence_ratio": 0.0,
            "evidence_sentence_ratio": 0.0,
            "rebuttal_sentence_ratio": 0.0,
            "strong_claim_ratio": 0.0,
            "evidence_quality_score": 0.0,
            "argumentation_depth_score": 3.0,
        }

    classified = classify_sentences(sentence_texts, doc)
    total = max(len(classified), 1)

    claims = sum(1 for s in classified if s["label"] == "Claim")
    evidence = sum(1 for s in classified if s["label"] == "Evidence")
    rebuttals = sum(1 for s in classified if s["label"] == "Rebuttal")

    claim_strength = classify_claim_strength(classified)
    strong_claims = sum(1 for c in claim_strength if c["strength"] == "strong")
    total_claims = max(len(claim_strength), 1)

    ev_quality = compute_evidence_quality(sentence_texts, doc)
    arg_depth = compute_argumentation_depth(doc, sentence_texts)

    return {
        "claim_sentence_ratio": round(claims / total, 4),
        "evidence_sentence_ratio": round(evidence / total, 4),
        "rebuttal_sentence_ratio": round(rebuttals / total, 4),
        "strong_claim_ratio": round(strong_claims / total_claims, 4),
        "evidence_quality_score": ev_quality.get("evidence_quality_score", 0.0),
        "argumentation_depth_score": arg_depth,
    }


# ---------------------------------------------------------------------------
# Main feature extraction
# ---------------------------------------------------------------------------

def extract_features(text: str) -> dict[str, float]:
    """Extract all features from essay text — both original 24 and extended."""
    content = text.strip()
    doc = _load_nlp()(content) if content and _load_nlp() is not None else None

    paragraphs = _paragraphs(content)
    sentences = list(doc.sents) if doc is not None else _sentence_split(content)
    sentence_texts = [
        sentence.text.strip() if hasattr(sentence, "text") else str(sentence).strip()
        for sentence in sentences
        if str(sentence).strip()
    ]
    words = [token.text for token in doc if token.is_alpha] if doc is not None else _word_tokens(content)
    lemmas = (
        [token.lemma_.lower() for token in doc if token.is_alpha]
        if doc is not None
        else [word.lower() for word in words]
    )

    paragraph_lengths = [len(_word_tokens(paragraph)) for paragraph in paragraphs]
    sentence_lengths = [len(_word_tokens(sentence)) for sentence in sentence_texts]
    syllable_total = sum(_syllable_count(word) for word in words)
    flesch_reading_ease, flesch_kincaid_grade = _readability_metrics(
        content, len(words), len(sentence_texts), syllable_total
    )

    alpha_words = [word for word in words if word.isalpha()]
    content_words = [word.lower() for word in alpha_words if word.lower() not in STOPWORDS]
    grammar_metrics = _language_tool_metrics(content, alpha_words)

    # ---- Original 24 features ----
    feature_map = {
        "word_count": float(len(alpha_words)),
        "char_count": float(len(content)),
        "num_paragraphs": float(len(paragraphs)),
        "has_intro": float(1 if paragraphs else 0),
        "has_conclusion": float(1 if len(paragraphs) >= 3 else 0),
        "avg_paragraph_length": _safe_mean(paragraph_lengths),
        "num_sentences": float(len(sentence_texts)),
        "avg_sentence_length": _safe_mean(sentence_lengths),
        "sentence_length_variance": _safe_variance(sentence_lengths),
        "avg_word_length": _safe_mean(len(word) for word in alpha_words),
        "type_token_ratio": float(len(set(lemmas)) / max(len(alpha_words), 1)),
        "lexical_density": float(len(content_words) / max(len(alpha_words), 1)),
        "flesch_reading_ease": float(flesch_reading_ease),
        "flesch_kincaid_grade": float(flesch_kincaid_grade),
        "passive_voice_ratio": float(_passive_voice_ratio(content, doc)),
        "transition_word_count": float(_transition_word_count(content)),
        "claim_word_count": float(_claim_word_count(lemmas)),
        "evidence_phrase_count": float(sum(content.lower().count(term) for term in EVIDENCE_PHRASES)),
        "named_entity_count": float(_named_entity_count(content, doc)),
        "num_unique_arguments": float(_num_unique_arguments(content, doc, lemmas)),
    }
    feature_map.update(grammar_metrics)

    # ---- Extended features (Phases 1-4) ----
    feature_map.update(_coherence_features(sentence_texts))
    feature_map.update(_anaphora_features(sentence_texts, doc))
    feature_map.update(_vocabulary_features(alpha_words, lemmas))
    feature_map.update(_sentence_level_features(sentence_texts, doc))
    feature_map.update(_topic_drift_features(paragraphs))
    feature_map.update(_originality_features(content, alpha_words))

    # Tone analysis
    try:
        from tone_analyzer import compute_tone_analysis
        tone = compute_tone_analysis(
            sentence_texts,
            list(doc.sents) if doc is not None and hasattr(doc, "sents") else None,
        )
        feature_map.update(tone)
    except Exception:
        feature_map["tone_formality_score"] = 0.5
        feature_map["tone_consistency_score"] = 1.0

    feature_map.update(_conciseness_features(content, alpha_words, content_words))
    feature_map.update(_argument_mining_features(sentence_texts, doc))

    # ---- Sanitise all values ----
    normalized = {}
    for column in ALL_FEATURE_COLUMNS:
        value = float(feature_map.get(column, 0.0))
        if math.isnan(value) or math.isinf(value):
            normalized[column] = 0.0
        else:
            normalized[column] = value
    return normalized

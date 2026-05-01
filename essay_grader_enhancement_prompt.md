# Essay Grader — Enhancement Prompt for Claude Opus
> Full context from planning session · Ready to paste directly into Claude Opus

---

## About This Document

This file contains the full context of an enhancement planning session for a locally-running **Electron-based Essay Grader desktop app**. The app grades essays on 4 criteria: **Structure, Clarity, Argument, and Grammar** using hand-crafted NLP features (31 total) fed into XGBoost models trained on Kaggle datasets (PERSUADE Corpus 2.0 + ASAP-AES).

Paste this entire file into Claude Opus and then ask your specific question or request code.

---

## System Specs (Hardware Constraints — Read Carefully)

| Component | Spec | Notes |
|---|---|---|
| **RAM** | 40GB | Plenty — all CPU-based pipelines, pandas, inference all fine |
| **VRAM** | 4GB | The main constraint — limits transformer fine-tuning |
| **Use case** | Offline desktop app | No cloud API, no internet required after setup |

### What is SAFE to run given 4GB VRAM

These models and tasks fit and work without any tricks:

| Model / Task | VRAM Used | Purpose |
|---|---|---|
| `MiniLM-L6-v2` | ~300MB | Sentence coherence, topic drift |
| `albert-base-v2` | ~500MB | Essay-level classification |
| `all-mpnet-base-v2` | ~800MB | Semantic similarity, essay comparison |
| `distilbert-base-uncased` inference | ~1.5GB | Argument mining, claim detection |
| `spaCy en_core_web_trf` inference | ~1.8GB | Best NLP pipeline |
| XGBoost GPU mode | ~200MB | Fast training |

These three can run **simultaneously** within 4GB:
```
MiniLM (300MB) + ALBERT (500MB) + DistilBERT (1.5GB) = ~2.3GB total
```

### What is possible WITH tricks (fp16 + grad checkpointing + batch=1)

| Task | After Tricks |
|---|---|
| DistilBERT fine-tuning | ~2.8–3.2GB ✅ |
| ALBERT fine-tuning | ~2.2GB ✅ |
| TinyBERT fine-tuning | ~1.5GB ✅ |
| MiniLM fine-tuning | ~1.3GB ✅ |

The three tricks:
```python
model.gradient_checkpointing_enable()           # -20% VRAM
# fp16 mixed precision                          # -40-50% VRAM
scaler = GradScaler()
# batch_size=1 + gradient accumulation steps=16 # simulates batch=16
```

### What is NOT possible in 4GB VRAM

- BERT-base fine-tuning (needs 8GB+)
- RoBERTa, DeBERTa, GPT-2, T5, Llama, Mistral — all out of range

---

## Existing App Stack (Already Built)

### Frontend
- Electron 30 + React 18 + Vite
- Tailwind CSS + shadcn/ui + Recharts

### Backend
- Python Flask server on `localhost:5050`, spawned by Electron on startup
- Communicates via IPC (Electron main ↔ Flask ↔ React renderer)

### ML & NLP (Already Implemented)
- **spaCy** `en_core_web_sm` — POS tagging, dependency parsing, NER
- **NLTK** — tokenization, stopwords
- **textstat** — Flesch-Kincaid, SMOG, readability scores
- **language-tool-python** — offline grammar error detection
- **XGBoost** — 4 separate regressors (one per criterion)

### Current 31 Features (Already Extracted)

#### Structure (7 features)
- `num_paragraphs`, `has_intro`, `has_conclusion`
- `avg_paragraph_length`, `num_sentences`
- `sentence_length_variance`, `longest_paragraph_ratio`

#### Clarity (8 features)
- `flesch_reading_ease`, `flesch_kincaid_grade`, `smog_index`
- `avg_word_length`, `type_token_ratio`
- `passive_voice_ratio`, `transition_word_count`, `avg_sentence_length`

#### Argument (8 features)
- `claim_word_count`, `evidence_phrase_count`, `counter_argument_count`
- `named_entity_count`, `unique_entity_types`
- `subject_count`, `modal_verb_count`, `word_count`

#### Grammar (8 features)
- `total_errors`, `errors_per_100_words`
- `spelling_errors`, `punctuation_errors`, `grammar_errors`, `style_errors`
- `spelling_error_rate`, `grammar_error_rate`

### Datasets Used
- **PERSUADE Corpus 2.0** — 26k essays, 6 trait scores mapped to 4 criteria
- **ASAP-AES** — 13k essays, holistic scores

### Database
- SQLite via SQLAlchemy — stores essay history, scores, suggestions

---

## Planned Enhancements (What Was Discussed)

These are all the enhancement ideas that were suggested, grouped by category. All are constrained to work within 40GB RAM and 4GB VRAM.

### Advanced NLP Features

#### Discourse & Coherence
- **Coreference Resolution** — check pronoun consistency (`spaCy coreferee`)
- **Discourse Coherence Score** — cosine similarity between consecutive sentence embeddings (use MiniLM)
- **Topic Drift Detection** — LDA topic modeling to flag off-topic paragraphs
- **Anaphora Detection** — flag unclear "this", "that", "it" references

#### Sentence-Level
- **Sentence Variety Score** — ratio of simple vs compound vs complex sentences via dependency parse depth
- **Hedge Detection** — count uncertain language ("might", "could") vs confident claims
- **Rhetorical Device Detection** — metaphors, anaphora, rhetorical questions via pattern matching
- **Sentence Similarity Clustering** — flag repetitive sentences using cosine similarity

#### Vocabulary & Lexical
- **Academic Word List (AWL) Coverage** — ratio of words from Coxhead's AWL (3,500 words)
- **Lexical Sophistication** — ratio of rare vs common words using frequency corpus
- **Word Concreteness Score** — Brysbaert concreteness norms dataset
- **Collocation Error Detection** — flag unnatural word pairs ("do a mistake" vs "make a mistake")

### Advanced ML Models

#### Upgrade Scoring
- **Fine-tune DistilBERT** on PERSUADE corpus — replace or augment XGBoost (use fp16 + batch=1)
- **Multi-task Learning** — one neural network predicts all 4 criteria simultaneously
- **Ensemble Model** — XGBoost (hand-crafted features) + DistilBERT (embeddings) → meta-learner

#### Feedback Generation
- **Span-level Error Highlighting** — token classification model highlights exact weak sentences
- **Argument Mining Model** — classify each sentence as Claim / Evidence / Rebuttal / Background (fine-tuned BERT on CDCP/PE dataset)
- **Claim Strength Classifier** — binary model: well-supported vs weak claim

### New Scoring Dimensions (New Criteria to Add)

| Criterion | Measures | Method |
|---|---|---|
| **Originality** | Clichés, overused phrases | Cliché corpus matching |
| **Cohesion** | Sentence-to-sentence flow | Sentence embedding cosine chain |
| **Tone Consistency** | Formal vs informal drift | POS + lexical formality model |
| **Evidence Quality** | Source citation strength | NER + citation pattern detection |
| **Argumentation Depth** | Shallow vs deep reasoning | Dependency parse tree depth |
| **Conciseness** | Wordiness, redundancy | Content word ratio |

### Application-Level ML Features

#### Smart Feedback
- **Automated Inline Suggestions** — underline weak sentences with tooltip explaining why
- **Before/After Rewrite Preview** — rewritten version of weakest sentence
- **Progress Tracking ML** — trend line across multiple drafts, predict next revision score

#### Comparison & Benchmarking
- **Percentile Ranking** — "better than 73% of essays on this topic"
- **Similar Essay Retrieval** — vector similarity to find top-3 similar high-scoring training essays
- **Topic-Aware Scoring** — detect essay type (argumentative/narrative/descriptive) → topic-specific model

#### Personalization
- **Writing Profile** — track recurring weaknesses across sessions
- **Adaptive Feedback** — prioritize suggestions based on historically lowest criterion
- **Improvement Velocity Score** — how fast each criterion is improving across submissions

### Additional Kaggle Datasets to Add

| Dataset | Adds |
|---|---|
| Feedback Prize 3 (Kaggle 2022) | Argument quality scoring |
| TOEFL11 Corpus | Non-native English essays |
| ArgMine (IBM Debater) | Claim/evidence classification |
| CommonLit Readability (Kaggle) | Fine-grained readability |

---

## Recommended Build Order (Hardware-Optimised)

```
Phase 1 → MiniLM sentence coherence scoring          (300MB VRAM, easy)
Phase 2 → AWL coverage + lexical sophistication       (CPU only)
Phase 3 → LDA topic drift detection                   (CPU only)
Phase 4 → Argument mining with DistilBERT inference   (1.5GB VRAM, CPU fine too)
Phase 5 → Fine-tune DistilBERT with fp16 + batch=1   (3.2GB VRAM, slow but works)
Phase 6 → Ensemble XGBoost + DistilBERT              (CPU inference, best accuracy)
Phase 7 → Inline span highlighting + rewrite preview  (application layer)
Phase 8 → Writing profile + progress tracking         (SQLite + pandas)
```

---

## Instructions for Claude Opus

You now have full context of this project. Here is what I need from you:

> **[REPLACE THIS LINE WITH YOUR SPECIFIC REQUEST]**

Examples of what you might ask:
- *"Write the full Python code for Phase 1 — MiniLM sentence coherence scoring, integrated into the existing Flask API"*
- *"Build the argument mining pipeline using DistilBERT that classifies each sentence as Claim / Evidence / Rebuttal / Background"*
- *"Write the fine-tuning script for DistilBERT on PERSUADE corpus optimised for 4GB VRAM using fp16 and gradient accumulation"*
- *"Add the AWL coverage and lexical sophistication features to the existing feature extraction pipeline"*
- *"Build the writing profile system using SQLite that tracks recurring weaknesses across sessions"*

### Key Constraints to Always Respect
- Max **4GB VRAM** — use fp16, gradient checkpointing, batch=1 where needed
- **40GB RAM** — no constraint here, use freely
- App is **fully offline** — no API calls to OpenAI, Anthropic, or any cloud service
- Backend is **Python Flask** on `localhost:5050`
- Frontend is **Electron + React**
- Database is **SQLite via SQLAlchemy**
- Existing features use **spaCy, NLTK, textstat, language-tool-python, XGBoost, joblib**

---

*Context document generated from enhancement planning session · Essay Grader Electron App*

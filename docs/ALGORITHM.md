# Full Project Algorithm Documentation

Project: The Red Pen / Essay Grader
Generated: 2026-04-28

This document explains the algorithms used across the full project: desktop startup, grading, feature extraction, scoring, feedback generation, persistence, profile analysis, training, and packaging support.

## 1. End-To-End Runtime Algorithm

The app is an offline desktop essay grader. The React renderer never talks directly to Python. It calls Electron IPC methods exposed by the preload script. The Electron main process forwards those calls to a Flask server running locally at `127.0.0.1:5050`.

Runtime flow:

1. Electron starts.
2. The main process checks whether the Flask server is healthy.
3. If the server is not running, Electron launches it.
4. The renderer accepts an essay from the user.
5. The renderer sends the essay through the secure preload IPC bridge.
6. Electron main sends an HTTP request to the Flask API.
7. Flask validates the input and calls the Python grading pipeline.
8. The grading pipeline extracts NLP features, predicts scores, creates feedback, runs sentence analysis, and returns a result payload.
9. Flask stores the result in SQLite and returns the saved result to Electron.
10. The renderer displays the report, history entry, profile data, and progress charts.

High-level pseudocode:

```text
start_app():
    ensure_python_server()
    open_browser_window()
    expose_ipc_handlers()

grade_from_ui(essay):
    if word_count(essay) < 20:
        disable_submit_or_return_error
    result = ipc.gradeEssay(essay)
    show_results(result)

api_grade(essay):
    validate essay has at least 20 words
    result = grade_essay(essay)
    saved = save_essay_result(essay, result)
    return merge(result, saved id, saved timestamp, essay text)
```

Relevant files:

- `src/main/main.js`
- `src/main/preload.js`
- `src/renderer/lib/api.js`
- `server/app.py`
- `server/grader.py`
- `server/models.py`

## 2. Server Startup Algorithm

Electron is responsible for starting and supervising the local Python backend.

Startup rules:

1. In packaged mode, Electron expects a PyInstaller executable at:
   `process.resourcesPath/server_bin/app.exe`
2. In development mode, Electron prefers:
   - `.venv-ml/Scripts/python.exe`
   - `.venv/Scripts/python.exe`
   - fallback: `python`
3. Electron sets runtime environment variables:
   - `ESSAY_GRADER_DB_PATH`
   - `ESSAY_GRADER_MODEL_PATH`
   - `ESSAY_GRADER_SAMPLE_PATH`
4. Electron polls `/health` until the Flask server is ready.
5. Packaged mode waits longer than development mode because the bundled server can take more time to boot.

Failure handling:

- Startup logs are written to `startup.log`.
- If the backend cannot start, Electron shows a startup error dialog and exits.
- If the backend exits during runtime, the process reference is cleared so it can be started again on the next health check path.

## 3. API Routing Algorithm

Flask exposes the local HTTP API.

Endpoint behavior:

```text
POST /grade:
    read JSON body
    essay = trim(body.essay)
    reject if essay has fewer than 20 words
    result = grade_essay(essay)
    saved = save_essay_result(essay, result)
    return result plus saved id, timestamp, and essay text

GET /health:
    load model status
    return server, model, model path, and database path info

GET /sample:
    return one shuffled sample essay

GET /history:
    return saved essay records ordered newest first

DELETE /history/<id>:
    delete one saved essay and its suggestions

GET /profile:
    return aggregate writing profile

GET /progress:
    return recent score trend data plus velocity labels

GET /benchmark:
    return availability of benchmark assets and empty benchmark data unless essay-specific scores are supplied internally
```

## 4. Model Bundle Loading Algorithm

The grader loads a model bundle from disk, then falls back to a deterministic demo bundle if loading fails.

Algorithm:

```text
load_model_bundle(force_reload=False):
    if cached bundle exists and reload not requested:
        return cached bundle

    model_path = ESSAY_GRADER_MODEL_PATH or models/essay_grader_models.pkl

    if model_path exists:
        try joblib.load(model_path)
        if it fails:
            try pickle.load(model_path)

    if loaded object is a modern bundle:
        require "criteria_models"
        return as-is

    if loaded object is a legacy dictionary of models:
        wrap it into:
            criteria_models = raw dict
            feature_columns = FEATURE_COLUMNS
            metadata.mode = "trained"

    if all loading fails:
        return build_demo_bundle(FEATURE_COLUMNS)
```

Expected bundle shape:

```text
{
    "criteria_models": {
        "structure": model,
        "clarity": model,
        "argument": model,
        "grammar": model,
        "cohesion": optional model,
        "originality": optional model,
        "conciseness": optional model
    },
    "feature_columns": [...],
    "metadata": {...}
}
```

Important current behavior:

- `training/train.py` trains only the four base criteria: `structure`, `clarity`, `argument`, `grammar`.
- `scripts/create_demo_model.py` creates deterministic weighted models for all seven criteria.
- At runtime, if a criterion model is missing from the loaded bundle, that criterion receives a neutral score of `5.0`.

Relevant files:

- `server/grader.py`
- `server/model_bundle.py`
- `training/train.py`
- `scripts/create_demo_model.py`

## 5. Feature Extraction Algorithm

Feature extraction is implemented in `server/features.py`. It produces a normalized dictionary containing the original 24 model features and extended NLP features.

Preprocessing:

1. Trim essay text.
2. Load spaCy once and cache it.
3. Prefer `en_core_web_sm`, then `en_core_web_md`.
4. If no spaCy model is available, use a blank English spaCy pipeline with a sentencizer.
5. Split paragraphs on blank lines.
6. Split sentences from spaCy if available, otherwise by punctuation.
7. Extract alphabetic word tokens.
8. Extract lemmas when spaCy is available, otherwise lowercase words.
9. Compute all feature values.
10. Replace missing, infinite, or NaN values with `0.0`.

Base feature columns:

```text
word_count
char_count
num_paragraphs
has_intro
has_conclusion
avg_paragraph_length
num_sentences
avg_sentence_length
sentence_length_variance
avg_word_length
type_token_ratio
lexical_density
flesch_reading_ease
flesch_kincaid_grade
passive_voice_ratio
transition_word_count
claim_word_count
evidence_phrase_count
named_entity_count
num_unique_arguments
grammar_error_count
grammar_errors_per_100_words
spelling_errors
punctuation_errors
```

Extended feature columns:

```text
discourse_coherence_score
min_sentence_similarity
sentence_similarity_std
repetitive_sentence_count
unresolved_pronoun_count
unclear_anaphora_count
awl_coverage
lexical_sophistication
word_concreteness_score
collocation_error_count
sentence_variety_score
hedge_word_count
confident_claim_ratio
rhetorical_question_count
anaphora_device_count
topic_drift_score
cliche_count
cliche_density
tone_formality_score
tone_consistency_score
content_word_ratio
redundant_phrase_count
claim_sentence_ratio
evidence_sentence_ratio
rebuttal_sentence_ratio
strong_claim_ratio
evidence_quality_score
argumentation_depth_score
```

Feature groups:

- Structure: paragraphs, sentence counts, paragraph length, introduction/conclusion signals.
- Clarity: readability metrics, word length, lexical density, passive voice, transitions.
- Argument: claim words, evidence phrases, named entities, unique argument proxies.
- Grammar: LanguageTool metrics when enabled, otherwise deterministic grammar heuristics.
- Coherence: MiniLM sentence embeddings, consecutive similarity, repetition count.
- Anaphora: unclear pronoun starts and unresolved pronoun counts.
- Vocabulary: Academic Word List coverage, rare-word ratio, concreteness, collocation errors.
- Sentence style: syntactic variety, hedges, confident claims, rhetorical questions.
- Topic drift: paragraph topic divergence through LDA when scikit-learn is available.
- Originality: cliche phrase counts and density.
- Tone: formal/informal POS and marker heuristics.
- Conciseness: content-word ratio and redundant phrase counts.
- Argument mining: sentence label ratios, claim strength, evidence quality, argumentation depth.

Grammar checking fallback:

```text
if language_tool_python is installed and enabled:
    use LanguageTool("en-US")
else:
    use heuristics:
        lowercase sentence starts
        repeated punctuation
        missing final punctuation
        repeated whitespace
        unusually long tokens as spelling proxies
```

LanguageTool is enabled only when `ESSAY_GRADER_ENABLE_LANG_TOOL=1` or `LANGUAGETOOL_HOME` is set.

## 6. Scoring Algorithm

The scoring criteria are:

```text
structure
clarity
argument
grammar
cohesion
originality
conciseness
```

The first four are the base trained criteria. The last three are advanced v2 criteria.

Per-criterion scoring:

```text
score_criterion(criterion, model, feature_map, feature_columns):
    if model exists:
        if model has predict_one:
            raw = model.predict_one(feature_map)
        else if pandas is available:
            raw = model.predict(DataFrame([feature_map values]))[0]
        else:
            raw = model.predict([[feature values]])[0]
    else:
        raw = 5.0

    return round(clamp(raw, min=1.0, max=10.0), 1)
```

The deterministic demo model uses `WeightedFeatureRegressor`:

```text
score = bias + sum(feature_value * feature_weight)
score = clamp(score, 1.0, 10.0)
```

Overall score:

```text
base_average = average(structure, clarity, argument, grammar)
advanced_average = average(cohesion, originality, conciseness)
overall = round(((base_average * 0.7 + advanced_average * 0.3) / 10) * 100)
```

Letter grade thresholds:

```text
93-100: A
90-92:  A-
87-89:  B+
83-86:  B
80-82:  B-
77-79:  C+
73-76:  C
70-72:  C-
67-69:  D+
63-66:  D
60-62:  D-
0-59:   F
```

## 7. Feedback Algorithm

Each criterion has a rule-based feedback generator. The generator receives the score and the extracted feature map.

Examples:

- Strong `structure` score: report clear beginning, middle, end, and paragraph flow.
- Low paragraph count: suggest clearer introduction, body, and conclusion paragraphs.
- High passive voice ratio: suggest more direct phrasing.
- Low evidence phrase count: suggest examples or cited support.
- High grammar errors per 100 words: suggest proofreading.
- High topic drift: suggest tightening paragraph focus.
- High cliche count: suggest replacing stock phrases.
- High redundant phrase count: suggest trimming wordy constructions.

Suggestion list algorithm:

```text
build_suggestions(scores, features):
    add structure suggestion if structure < 7
    add transition suggestion if transition count < 2
    add argument support suggestion if argument < 7
    add clarity suggestion if clarity < 7
    add grammar suggestion if grammar < 7 or grammar errors are high
    add cohesion suggestion if cohesion < 7
    add originality suggestion if originality < 7
    add conciseness suggestion if conciseness < 7

    if no suggestions:
        add refinement message

    return first 6 suggestions
```

## 8. Argument Mining Algorithm

Argument mining is deterministic and sentence-based.

Sentence classification:

```text
for each sentence:
    claim_score = count claim indicator phrases
    evidence_score = count evidence indicator phrases
    rebuttal_score = count rebuttal indicator phrases

    boost claim score for first and last positions
    boost claim score for modal verbs such as should, must, need to
    boost evidence score for numbers, percentages, and direct quotes

    if max score < 0.5:
        label = Background
        confidence = 0.5
    else:
        label = max scoring class
        confidence = max_score / sum(scores), capped at 0.95
```

Claim strength:

```text
for each Claim sentence:
    if an Evidence sentence exists within two sentences before or after:
        strength = strong
    else:
        strength = weak
```

Evidence quality:

```text
score = 1.0
score += named_source_count * 1.5
score += citation_phrase_count * 2.0
score += direct_quote_count * 1.0
score = clamp(score, 1.0, 10.0)
```

Essay type detection:

- `argumentative`: argument keywords, claim indicators, evidence indicators, rebuttal indicators.
- `narrative`: narrative keywords and repeated first-person usage.
- `descriptive`: descriptive keywords.
- `expository`: default structural baseline.

The type with the highest score is returned.

## 9. Sentence-Level Weakness Algorithm

The grader also scores individual sentences with lightweight heuristics.

Sentence scoring:

```text
score = 10.0

if sentence has more than 40 words:
    subtract 1.5
if sentence has fewer than 5 words and is not a question:
    subtract 1.5
if sentence starts with "There is", "There are", "There was", or "There were":
    subtract 1.5
if sentence contains simple passive voice pattern:
    subtract 1.5

score = max(score, 1.0)
is_weak = score < 6.0
```

The result is returned as:

```text
{
    text,
    score,
    issues,
    is_weak
}
```

## 10. Rewrite Preview Algorithm

The rewrite engine is deterministic and offline. It does not call an LLM.

Rewrite selection:

1. If sentence scores are available, inspect weakest sentences first.
2. Otherwise inspect sentences in original order.
3. Apply the first rewrite rule that changes the sentence.
4. Return only one preview.

Rewrite rule priority:

1. Simplify wordy phrases using `REDUNDANT_PHRASES`.
2. Remove hedging phrases such as `perhaps`, `somewhat`, or `it seems that`.
3. Convert simple passive pattern `X was VERBed by Y` to `Y VERBed X`.

If no rule changes any sentence, the rewrite preview is `None`.

## 11. Persistence Algorithm

SQLite persistence is handled through SQLAlchemy.

Tables:

- `essays`
- `suggestions`
- `writing_profile`

Save algorithm:

```text
save_essay_result(essay_text, result):
    create Essay row
    store word count, seven criteria, overall, grade, essay type
    flush to obtain essay id
    create Suggestion rows for each suggestion
    commit
    refresh essay
    update writing profile
    commit profile update
    return serialized essay
```

History algorithm:

```text
list_essay_history():
    query essays ordered by graded_at descending
    eager-load suggestions
    serialize rows into dictionaries
```

Delete algorithm:

```text
delete_essay_record(id):
    fetch Essay by id
    if missing:
        return false
    delete essay
    cascade deletes suggestions
    commit
    return true
```

Schema migration behavior:

- On startup, `init_db()` checks whether v2 columns exist.
- If an existing database is missing required v2 columns, the current implementation deletes and recreates the database.
- Required v2 columns are `cohesion`, `originality`, `conciseness`, and `essay_type`.

## 12. Writing Profile Algorithm

The writing profile keeps one aggregate profile row.

Running average update:

```text
old_average = profile.avg_criterion
n = profile.total_submissions
new_n = n + 1
new_average = ((old_average * n) + new_score) / new_n
```

After each grade:

1. Update the average for all seven criteria.
2. Increment `total_submissions`.
3. Set `weakest_criterion` to the lowest average.
4. Set `strongest_criterion` to the highest average.
5. Update `updated_at`.

Progress algorithm:

- Query up to 20 essays in chronological order.
- Return per-essay scores for charting.

Velocity algorithm:

```text
for each criterion:
    x = [0, 1, 2, ... n-1]
    y = criterion scores
    slope = covariance(x, y) / variance(x)

    if slope > 0.1:
        direction = improving
    else if slope < -0.1:
        direction = declining
    else:
        direction = stable
```

## 13. Sample Essay Algorithm

The sample provider gives the UI an offline sample essay.

Source priority:

1. `ESSAY_GRADER_SAMPLE_PATH`
2. `training/data/essay_training_processed.csv`
3. `training/data/asap_plus_plus.csv`
4. `training/data/asap_aes.tsv`
5. Embedded fallback essays

Algorithm:

```text
load essays once
discard essays with fewer than 20 words
deduplicate while preserving source order
shuffle into a queue
avoid returning the same essay first after reshuffle
return essay, word count, pool size, source path
```

## 14. Training Data Algorithm

Training data is prepared in `training/preprocess.py`.

Dataset sources:

- ASAP++ from Hugging Face dataset `nlpatunt/D_ASAP_plus_plus`
- ASAP AES from Hugging Face file mirror
- PERSUADE 2.0 from Google Drive, summarized for discourse analysis

ASAP AES mapping:

- Only essay sets 7 and 8 are used.
- Set 7:
  - trait 1 -> argument
  - trait 2 -> structure
  - trait 3 -> clarity
  - trait 4 -> grammar
  - rubric range: 0 to 3
- Set 8:
  - trait 1 -> argument
  - trait 2 -> structure
  - traits 3 and 4 average -> clarity
  - traits 5 and 6 average -> grammar
  - rubric range: 1 to 6

ASAP++ mapping:

- `Content` and `Prompt Adherence` -> argument
- `Organization` and `Narrativity` -> structure
- `Word Choice` and `Language` -> clarity
- `Sentence Fluency` and `Conventions` -> grammar

Score normalization:

```text
scaled = 1.0 + 9.0 * ((raw_score - rubric_min) / (rubric_max - rubric_min))
```

Training row construction:

```text
for each valid essay:
    map dataset traits to app criteria
    normalize to 1-10 score scale
    extract FEATURE_COLUMNS
    save row to training/data/essay_training_processed.csv
```

PERSUADE summary:

- Groups rows by essay id.
- Stores full essay text, holistic score, word count, discourse type counts, and discourse effectiveness counts.
- Saves to `training/data/persuade_discourse_summary.csv`.

## 15. Supervised Model Training Algorithm

Training is implemented in `training/train.py`.

Model training:

```text
read essay_training_processed.csv
feature_columns = intersection(FEATURE_COLUMNS, dataframe columns)

for each base criterion in structure, clarity, argument, grammar:
    drop rows where criterion label is missing
    split rows into train/test with test_size=0.2 and random_state=42

    if XGBoost is available:
        use XGBRegressor
    else:
        use RandomForestRegressor

    fit estimator
    predict test split
    compute RMSE
    store model and metrics

write joblib bundle to models/essay_grader_models.pkl
```

XGBoost settings:

```text
n_estimators = 200
max_depth = 5
learning_rate = 0.05
objective = reg:squarederror
subsample = 0.9
colsample_bytree = 0.9
random_state = 42
```

Random forest fallback:

```text
n_estimators = 300
min_samples_leaf = 2
random_state = 42
```

Saved metadata includes:

- training mode
- estimator name
- criteria
- RMSE per criterion
- row counts
- target min, max, mean
- processed data paths

## 16. DistilBERT Fine-Tuning Algorithm

`training/finetune_distilbert.py` provides an optional multi-task neural scorer.

Model:

- DistilBERT encoder
- One regression head per base criterion
- Criteria: `structure`, `clarity`, `argument`, `grammar`

Training behavior:

1. Load processed training data.
2. Keep rows with all four base criterion labels.
3. Shuffle rows.
4. Limit to `MAX_TRAIN_SAMPLES = 500` for CPU feasibility.
5. Tokenize with `distilbert-base-uncased`.
6. Split 80/20 into train and validation.
7. Train with MSE loss.
8. Use mixed precision only on CUDA.
9. Save the best validation model to `models/distilbert_essay_scorer`.

Current ensemble note:

- `server/ensemble.py` can load DistilBERT and optional Ridge meta-learners.
- The main `grade_essay()` path currently uses the bundle models in `server/grader.py`; it does not call `EnsembleScorer`.

## 17. Benchmarking Algorithm

Benchmark assets are created by `training/precompute_embeddings.py`.

Precompute algorithm:

```text
read essay_training_processed.csv
encode essays with all-MiniLM-L6-v2
save embeddings to models/training_embeddings.npy
save score arrays to models/score_distributions.npz
```

Percentile algorithm:

```text
percentile = count(training_scores <= essay_score) / count(training_scores) * 100
```

Similar essay algorithm:

```text
normalize submitted essay embedding
normalize all training embeddings
similarity = training_embeddings dot essay_embedding
return top k highest similarities
```

Current endpoint note:

- `GET /benchmark` currently reports availability data.
- Full essay-specific benchmark output requires passing scores and an essay embedding into `get_benchmark_data()`.

## 18. Frontend State Algorithm

The React app uses local component state rather than a global state manager.

Main state:

- `page`: home, results, history, or profile
- `essayText`: current draft or history essay text
- `latestResult`: current grading payload
- `historyVersion`: incremented after grading to refresh history
- `backendStatus`: online/offline/checking state from `/health`

Page routing is internal state routing. There is no external router.

History normalization:

- Fresh grading results store each criterion as `{ score, feedback }`.
- History records store criteria as numeric database columns.
- `normalizeHistoryEntry()` converts history rows back into the result-like UI shape and generates fallback feedback where needed.

## 19. Build And Packaging Algorithm

Packaging has two major parts:

1. Build the Python server into `dist_server/app/app.exe`.
2. Build the Electron app and copy `dist_server/app` as an extra resource.

Server build:

```text
npm run server:build
```

This calls `scripts/build_server.py`, which:

1. Clears `dist_server`, PyInstaller work, and PyInstaller spec directories.
2. Runs PyInstaller in one-folder mode.
3. Adds targeted hidden imports.
4. Collects required data packages such as spaCy, XGBoost, textstat, sentence-transformers, tokenizers, sklearn, scipy, and torch data.
5. Excludes heavy unused CUDA, testing, GUI, and unrelated transformer modules.
6. Copies `models` beside the server executable.

Windows package:

```text
npm run package:win
```

This runs:

1. `npm run server:build`
2. `npm run assets:windows`
3. `npm run build`
4. `electron-builder --win nsis`

## 20. Fallback Summary

The project is designed to keep working offline even when optional components are missing.

Fallbacks:

- Missing trained model -> deterministic demo bundle.
- Missing joblib loader -> pickle loader.
- Missing modern bundle shape -> legacy model dictionary wrapper.
- Missing criterion model -> neutral score `5.0`.
- Missing spaCy model -> blank English sentencizer.
- Missing textstat -> manual Flesch and Flesch-Kincaid formulas.
- Missing LanguageTool or disabled LanguageTool -> grammar heuristics.
- Missing sentence-transformer -> coherence values default to `0.0`.
- Missing benchmark distributions -> percentiles are `None`.
- Missing benchmark embeddings -> similar essays list is empty.
- Missing sample data -> embedded fallback essays.


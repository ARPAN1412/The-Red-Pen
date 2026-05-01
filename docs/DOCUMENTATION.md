# Full Project Documentation

Project: The Red Pen / Essay Grader
Generated: 2026-04-28

This document describes the full project structure, runtime behavior, setup, APIs, database, training pipeline, and packaging workflow.

## 1. Project Summary

The Red Pen is an offline desktop essay grading application. It uses:

- Electron for the desktop shell.
- React for the renderer UI.
- A local Flask server for grading.
- SQLite for local history and profile data.
- Python NLP and ML libraries for feature extraction and scoring.

The app grades essays across seven dimensions:

```text
structure
clarity
argument
grammar
cohesion
originality
conciseness
```

No cloud grading API is required. After dependencies and models are available locally, the main grading flow runs on the user's machine.

## 2. Actual Tech Stack

Frontend and desktop:

| Area | Technology |
| --- | --- |
| Desktop shell | Electron `^28.0.0` |
| Renderer | React `^18.3.0` |
| Bundler | Vite `^5.3.0` with `electron-vite` |
| Styling | Tailwind CSS `^3.4.0` |
| UI primitives | shadcn-style local components |
| Icons | `lucide-react` |
| Charts | `recharts` |

Backend and ML:

| Area | Technology |
| --- | --- |
| API server | Flask |
| CORS | flask-cors |
| Database | SQLite |
| ORM | SQLAlchemy |
| NLP | spaCy, textstat, optional LanguageTool |
| ML | XGBoost, scikit-learn, NumPy, pandas |
| Embeddings | sentence-transformers / MiniLM |
| Neural optional model | DistilBERT through torch and transformers |
| Packaging | PyInstaller plus electron-builder |

## 3. Main Directory Structure

```text
essay Grader/
|-- src/
|   |-- main/
|   |   |-- main.js
|   |   `-- preload.js
|   `-- renderer/
|       |-- App.jsx
|       |-- main.jsx
|       |-- styles.css
|       |-- lib/
|       |-- pages/
|       |-- components/
|       `-- components/ui/
|-- server/
|   |-- app.py
|   |-- grader.py
|   |-- features.py
|   |-- model_bundle.py
|   |-- models.py
|   |-- argument_miner.py
|   |-- benchmarking.py
|   |-- nlp_models.py
|   |-- profile_engine.py
|   |-- rewriter.py
|   |-- sample_provider.py
|   |-- tone_analyzer.py
|   |-- word_lists.py
|   `-- requirements.txt
|-- training/
|   |-- download_datasets.py
|   |-- download_extra_datasets.py
|   |-- preprocess.py
|   |-- train.py
|   |-- precompute_embeddings.py
|   |-- finetune_distilbert.py
|   `-- data/
|-- scripts/
|   |-- run-python.mjs
|   |-- run-electron-vite.mjs
|   |-- create_demo_model.py
|   |-- build_server.py
|   |-- generate_app_assets.py
|   |-- test_grading.py
|   `-- write_shortcut_helper.py
|-- models/
|   |-- essay_grader_models.pkl
|   |-- score_distributions.npz
|   |-- training_embeddings.npy
|   `-- distilbert_essay_scorer/
|-- build/
|-- dist/
|-- dist-electron/
|-- dist_server/
|-- release/
|-- package.json
|-- electron.vite.config.mjs
|-- tailwind.config.cjs
|-- README.md
`-- docs/
```

Generated or packaged folders:

- `node_modules/`: Node dependencies.
- `dist/`: built renderer.
- `dist-electron/`: built Electron main and preload output.
- `dist_server/`: PyInstaller server bundle.
- `release/`: electron-builder installer output.
- `build/pyinstaller/`: PyInstaller work/spec output.
- `.venv/` and `.venv-ml/`: local Python environments.

Note: the root-level `main.js` appears to be generated Electron/default app output. The configured project entry is `src/main/main.js`, built to `dist-electron/main/main.js`.

## 4. Runtime Architecture

```text
React renderer
    |
    | calls window.api methods
    v
Preload IPC bridge
    |
    | ipcRenderer.invoke(...)
    v
Electron main process
    |
    | local HTTP request
    v
Flask server at 127.0.0.1:5050
    |
    | grade_essay(), SQLAlchemy
    v
Model bundle, feature extraction, SQLite database
```

The renderer is isolated from Node.js. Only methods exposed through `src/main/preload.js` are available as `window.api`.

## 5. Important Files

Electron:

| File | Purpose |
| --- | --- |
| `src/main/main.js` | Starts the Python server, creates the BrowserWindow, defines IPC handlers. |
| `src/main/preload.js` | Exposes safe `window.api` methods to the renderer. |
| `electron.vite.config.mjs` | Configures main, preload, renderer builds and aliases. |

Renderer:

| File | Purpose |
| --- | --- |
| `src/renderer/App.jsx` | App state, page switching, health polling, grading flow. |
| `src/renderer/pages/Home.jsx` | Essay input workspace and sample loading. |
| `src/renderer/pages/Results.jsx` | Score report, NLP insights, sentence analysis, rewrite preview. |
| `src/renderer/pages/History.jsx` | SQLite history listing, review, delete. |
| `src/renderer/pages/Profile.jsx` | Writing profile, averages, progress, velocity. |
| `src/renderer/lib/api.js` | Renderer wrapper around `window.api`. |
| `src/renderer/lib/utils.js` | Class merging, labels, timestamps, score colors. |

Backend:

| File | Purpose |
| --- | --- |
| `server/app.py` | Flask routes. |
| `server/grader.py` | Main scoring orchestration. |
| `server/features.py` | Feature extraction. |
| `server/model_bundle.py` | Deterministic demo/fallback model. |
| `server/models.py` | SQLAlchemy models and persistence. |
| `server/profile_engine.py` | Aggregates writing profile and progress velocity. |
| `server/argument_miner.py` | Claim/evidence/rebuttal classification. |
| `server/rewriter.py` | Offline rewrite suggestions. |
| `server/benchmarking.py` | Percentile and similar essay utilities. |
| `server/nlp_models.py` | Lazy MiniLM model loading and embedding helpers. |
| `server/sample_provider.py` | Sample essay source selection and shuffle queue. |
| `server/tone_analyzer.py` | Formality and tone consistency features. |
| `server/word_lists.py` | Embedded word lists for offline operation. |

Training:

| File | Purpose |
| --- | --- |
| `training/download_datasets.py` | Downloads ASAP AES, ASAP++, and PERSUADE data. |
| `training/preprocess.py` | Maps datasets to criteria and extracts training features. |
| `training/train.py` | Trains one regressor per base criterion. |
| `training/precompute_embeddings.py` | Creates benchmark embeddings and score distributions. |
| `training/finetune_distilbert.py` | Optional DistilBERT multi-task scorer training. |

Scripts:

| File | Purpose |
| --- | --- |
| `scripts/run-python.mjs` | Runs Python scripts with `.venv-ml`, `.venv`, or system Python. |
| `scripts/run-electron-vite.mjs` | Starts electron-vite dev/preview with correct Electron binary behavior. |
| `scripts/create_demo_model.py` | Creates the deterministic demo model bundle. |
| `scripts/build_server.py` | Builds the Flask server with PyInstaller. |
| `scripts/generate_app_assets.py` | Generates Windows app icons from the source image. |
| `scripts/test_grading.py` | Calls local `/health` and `/grade` for manual API verification. |

## 6. Setup

Install Node dependencies:

```bash
npm install
```

Create a Python environment for backend and ML work:

```bash
py -3.12 -m venv .venv-ml
.\.venv-ml\Scripts\python.exe -m pip install -r server/requirements.txt
```

Install the spaCy English model:

```bash
.\.venv-ml\Scripts\python.exe -m pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.7.1/en_core_web_sm-3.7.1-py3-none-any.whl
```

Optional NLTK resources, if code paths or future scripts need them:

```bash
.\.venv-ml\Scripts\python.exe -m nltk.downloader punkt averaged_perceptron_tagger stopwords
```

Create a demo model if a trained model is not available:

```bash
npm run model:demo
```

Start the desktop app:

```bash
npm run dev
```

## 7. npm Scripts

| Script | Command | Purpose |
| --- | --- | --- |
| `npm run dev` | `node scripts/run-electron-vite.mjs dev` | Start Electron + Vite development mode. |
| `npm run build` | `electron-vite build` | Build renderer, main, and preload output. |
| `npm run start` | `node scripts/run-electron-vite.mjs preview` | Preview the built app. |
| `npm run electron:build` | `electron-builder` | Package the Electron app. |
| `npm run assets:windows` | Python asset script | Generate `build/icon.png` and `build/icon.ico`. |
| `npm run server:build` | Python PyInstaller script | Build standalone Flask server executable. |
| `npm run package:win` | chained build command | Build server, assets, app, and Windows installer. |
| `npm run python:dev` | `server/app.py` | Start only the Flask server. |
| `npm run datasets:download` | `training/download_datasets.py` | Download main datasets. |
| `npm run model:demo` | `scripts/create_demo_model.py` | Write demo model bundle. |
| `npm run preprocess` | `training/preprocess.py` | Build processed training CSV. |
| `npm run train` | preprocess plus train | Train base regressors and save bundle. |

## 8. Environment Variables

| Variable | Purpose |
| --- | --- |
| `ESSAY_GRADER_DB_PATH` | Overrides SQLite database path. Electron sets this to the userData directory at runtime. |
| `ESSAY_GRADER_MODEL_PATH` | Overrides model bundle path. |
| `ESSAY_GRADER_SAMPLE_PATH` | Overrides sample essay source path. |
| `ESSAY_GRADER_PYTHON_CMD` | Overrides Python command in development mode. |
| `ESSAY_GRADER_ENABLE_LANG_TOOL` | Set to `1` to enable LanguageTool grammar checking. |
| `LANGUAGETOOL_HOME` | Enables LanguageTool when offline assets are configured. |
| `ELECTRON_RENDERER_URL` | Used by electron-vite dev mode to load the renderer dev server. |

## 9. API Reference

Base URL:

```text
http://127.0.0.1:5050
```

### `POST /grade`

Grades and saves one essay.

Request:

```json
{
  "essay": "Essay text..."
}
```

Validation:

- Essay must contain at least 20 words.

Response includes:

```text
id
graded_at
essay_text
word_count
model_mode
overall
grade
structure
clarity
argument
grammar
cohesion
originality
conciseness
suggestions
sentence_classifications
claim_strength_analysis
evidence_quality
essay_type
sentence_scores
weak_sentences
rewrite_preview
extended_features
```

### `GET /health`

Returns backend, model, and database status.

Key fields:

```text
status
model_ready
model_mode
model_estimator
model_path
model_exists_on_disk
db_path
```

### `GET /sample`

Returns a sample essay and source metadata.

Fields:

```text
essay
word_count
pool_size
source_path
```

### `GET /history`

Returns saved essays ordered newest first.

### `DELETE /history/<id>`

Deletes one saved essay.

Success:

```json
{
  "status": "deleted",
  "id": 1
}
```

Missing row returns `404`.

### `GET /profile`

Returns the aggregate writing profile.

Fields:

```text
total_submissions
averages
weakest_criterion
strongest_criterion
updated_at
```

### `GET /progress`

Returns recent essays and velocity data.

Fields:

```text
essays
velocity
```

### `GET /benchmark`

Returns benchmark availability and empty/default benchmark data unless essay-specific benchmark inputs are passed internally.

Fields:

```text
percentiles
overall_percentile
similar_essays
distributions_available
embeddings_available
```

## 10. IPC Bridge

`src/main/preload.js` exposes:

```text
window.api.gradeEssay(essay)
window.api.getHistory()
window.api.deleteHistory(id)
window.api.getHealth()
window.api.getSampleEssay()
window.api.getProfile()
window.api.getProgress()
```

The renderer wraps these calls in `src/renderer/lib/api.js` through `graderApi`.

Electron main handles:

```text
grade-essay
get-history
delete-history
get-health
get-sample-essay
get-profile
get-progress
```

## 11. Database Schema

The database is SQLite. In development, the default database is `essays.db` at the project root. In packaged runtime, Electron sets the database path to the app `userData` directory.

### `essays`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | Integer | Primary key. |
| `essay_text` | Text | Original essay text. |
| `word_count` | Integer | Word count from feature extraction. |
| `structure` | Float | 1-10 score. |
| `clarity` | Float | 1-10 score. |
| `argument` | Float | 1-10 score. |
| `grammar` | Float | 1-10 score. |
| `cohesion` | Float | 1-10 score. |
| `originality` | Float | 1-10 score. |
| `conciseness` | Float | 1-10 score. |
| `overall` | Float | 0-100 score. |
| `grade` | String | Letter grade. |
| `essay_type` | String | Detected essay type. |
| `graded_at` | DateTime | UTC timestamp. |

### `suggestions`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | Integer | Primary key. |
| `essay_id` | Integer | Foreign key to `essays.id`. |
| `suggestion` | Text | One feedback suggestion. |

### `writing_profile`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | Integer | Primary key. |
| `total_submissions` | Integer | Count of graded essays. |
| `avg_structure` | Float | Running average. |
| `avg_clarity` | Float | Running average. |
| `avg_argument` | Float | Running average. |
| `avg_grammar` | Float | Running average. |
| `avg_cohesion` | Float | Running average. |
| `avg_originality` | Float | Running average. |
| `avg_conciseness` | Float | Running average. |
| `weakest_criterion` | String | Lowest average criterion. |
| `strongest_criterion` | String | Highest average criterion. |
| `created_at` | DateTime | UTC timestamp. |
| `updated_at` | DateTime | UTC timestamp. |

Migration note:

- `init_db()` recreates an outdated database if v2 columns are missing.
- This preserves schema correctness but deletes the old local development database file when migration is triggered.

## 12. Grading Result Shape

Each criterion in a fresh grading result is shaped like:

```json
{
  "score": 8.4,
  "feedback": "Criterion-specific feedback text."
}
```

The full result also includes:

```text
overall
grade
word_count
model_mode
suggestions
sentence_classifications
claim_strength_analysis
evidence_quality
essay_type
sentence_scores
weak_sentences
rewrite_preview
extended_features
```

History rows store criterion scores as numeric columns. The React app converts them back into result-like objects through `normalizeHistoryEntry()`.

## 13. Frontend Pages

### Home

File: `src/renderer/pages/Home.jsx`

Responsibilities:

- Accept essay input.
- Display live word count.
- Disable grading below 20 words.
- Load sample essays.
- Navigate to history.
- Submit essay to `graderApi.gradeEssay()`.

### Results

File: `src/renderer/pages/Results.jsx`

Responsibilities:

- Display overall score, grade, word count, saved time.
- Show radar chart across seven criteria.
- Show four base criteria and three advanced criteria.
- Show suggestions.
- Show NLP insight metrics.
- Show rewrite preview.
- Show sentence classifications and weak sentence markers.

### History

File: `src/renderer/pages/History.jsx`

Responsibilities:

- Load saved essays from `/history`.
- Display saved score summary.
- Reopen a history record in Results view.
- Delete a record.

### Profile

File: `src/renderer/pages/Profile.jsx`

Responsibilities:

- Load `/profile` and `/progress`.
- Display total submissions.
- Show strongest and weakest criteria.
- Show average-score radar.
- Show improvement velocity.
- Show recent score progress chart.

## 14. Model And Asset Files

Current model assets are stored in `models/`:

| File | Purpose |
| --- | --- |
| `essay_grader_models.pkl` | Main model bundle loaded by the grader. |
| `training_embeddings.npy` | Precomputed MiniLM embeddings for similar essay lookup. |
| `score_distributions.npz` | Training score arrays for percentile calculation. |
| `distilbert_essay_scorer/model.pt` | Optional DistilBERT model weights. |
| `distilbert_essay_scorer/tokenizer.json` | DistilBERT tokenizer data. |
| `distilbert_essay_scorer/tokenizer_config.json` | Tokenizer config. |

Build assets:

| File | Purpose |
| --- | --- |
| `build/icon.png` | App icon image. |
| `build/icon.ico` | Windows installer/app icon. |
| `ChatGPT Image Apr 18, 2026, 07_13_47 PM.png` | Source image for generated icons. |

## 15. Training Workflow

Download datasets:

```bash
npm run datasets:download
```

Preprocess:

```bash
npm run preprocess
```

Train the base model bundle:

```bash
npm run train
```

Precompute benchmark data:

```bash
node scripts/run-python.mjs training/precompute_embeddings.py
```

Optional DistilBERT fine-tuning:

```bash
node scripts/run-python.mjs training/finetune_distilbert.py
```

Training outputs:

```text
training/data/essay_training_processed.csv
training/data/persuade_discourse_summary.csv
models/essay_grader_models.pkl
models/training_embeddings.npy
models/score_distributions.npz
models/distilbert_essay_scorer/
```

Important model note:

- `training/train.py` trains base criteria only: `structure`, `clarity`, `argument`, `grammar`.
- The deterministic demo bundle contains models for all seven criteria.
- If a trained bundle does not include `cohesion`, `originality`, or `conciseness`, runtime scoring returns `5.0` for each missing advanced criterion.

## 16. Build And Packaging Workflow

Build server:

```bash
npm run server:build
```

Generate Windows assets:

```bash
npm run assets:windows
```

Build Electron output:

```bash
npm run build
```

Package Windows installer:

```bash
npm run package:win
```

`electron-builder` packages:

- `dist/**/*`
- `dist-electron/**/*`
- `dist_server/app/` as `server_bin/`

The configured Windows target is NSIS x64.

## 17. Manual Verification

Start only the Python server:

```bash
npm run python:dev
```

Run the API smoke test in another terminal:

```bash
node scripts/run-python.mjs scripts/test_grading.py
```

Expected checks:

- `/health` returns `status: ok`.
- `/grade` returns an overall score, letter grade, criterion scores, suggestions, sentence classifications, and extended features.

Build verification:

```bash
npm run build
```

Packaging verification:

```bash
npm run package:win
```

## 18. Operational Notes

Offline behavior:

- The app is designed for local/offline grading after setup.
- Some optional assets, such as sentence-transformer models, may need to be present locally for full extended feature behavior.
- If optional NLP models are unavailable, the backend falls back to safe default metrics.

Logs:

- Electron startup logs are written to `startup.log` in app `userData` when possible.
- Development logs may appear in `dev_stdout.log`, `dev_stderr.log`, `server_pack_stdout.log`, and related files.

Database:

- Development default: project `essays.db`.
- Packaged runtime: Electron userData `essays.db`.

Generated data:

- The repo contains generated and packaged output directories.
- For source-level maintenance, focus on `src/`, `server/`, `training/`, `scripts/`, `models/`, config files, and docs.

## 19. Known Constraints And Caveats

- The app is not currently a git repository in this workspace.
- The checked-in `.gitignore` excludes generated folders and local data, but the workspace currently contains some generated artifacts.
- `GET /benchmark` does not currently compute benchmark data for the latest submitted essay through the public route.
- `server/ensemble.py` is available but not wired into the main `grade_essay()` path.
- Advanced criteria are only model-backed when the loaded bundle contains those models.
- LanguageTool is intentionally disabled unless explicitly enabled through environment variables.
- The database migration strategy for missing v2 columns recreates the database file.
- The backend returns `rewrite_preview` without a `was_changed` field, while `RewritePreview.jsx` currently checks that field before rendering. Until one side is adjusted, rewrite suggestions may be present in the API response but hidden in the UI.

## 20. Maintenance Checklist

When changing scoring:

1. Update `server/features.py` if new signals are needed.
2. Update `server/grader.py` for scoring, feedback, or result payload changes.
3. Update `server/models.py` if persisted fields change.
4. Update `src/renderer/pages/Results.jsx` if the UI must display new fields.
5. Update training scripts if the feature columns or criteria change.
6. Regenerate or retrain `models/essay_grader_models.pkl`.
7. Run the API smoke test.
8. Run the Electron build.

When changing packaging:

1. Update `scripts/build_server.py` for Python dependencies and PyInstaller imports.
2. Update `package.json` `build.extraResources` if packaged resource paths change.
3. Run `npm run server:build`.
4. Run `npm run package:win`.
5. Confirm the packaged app starts and `/health` reports the expected model path and database path.

# Essay Grader — Electron App Tech Stack
> Desktop app · No cloud API · Kaggle datasets · Local ML model

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Architecture Diagram](#architecture-diagram)
3. [Frontend — Electron + React](#frontend--electron--react)
4. [Backend — Python ML Server](#backend--python-ml-server)
5. [ML Model & Training](#ml-model--training)
6. [Datasets from Kaggle](#datasets-from-kaggle)
7. [Database](#database)
8. [NLP & Feature Engineering](#nlp--feature-engineering)
9. [IPC — Electron ↔ Python Bridge](#ipc--electron--python-bridge)
10. [Project Folder Structure](#project-folder-structure)
11. [Full Dependency List](#full-dependency-list)
12. [Build & Packaging](#build--packaging)
13. [Development Roadmap](#development-roadmap)

---

## Project Overview

| Property | Detail |
|---|---|
| App Type | Cross-platform Desktop (Windows, macOS, Linux) |
| Runtime | Electron 30+ |
| AI Engine | Local Python ML model (no internet required) |
| Grading Criteria | Structure · Clarity · Argument · Grammar |
| Output | Score per criterion (1–10) + letter grade + feedback |
| Data Source | Kaggle essay scoring datasets |
| Offline | Fully offline after setup |

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────┐
│                 ELECTRON APP                     │
│                                                  │
│  ┌──────────────┐       ┌──────────────────────┐ │
│  │  Renderer    │       │    Main Process      │ │
│  │  (React UI)  │◄─IPC─►│  (electron main.js)  │ │
│  └──────────────┘       └────────┬─────────────┘ │
└───────────────────────────────────┼───────────────┘
                                    │ child_process / HTTP
                                    ▼
                     ┌──────────────────────────┐
                     │   Python Flask Server    │
                     │   (runs locally on boot) │
                     │                          │
                     │  ┌────────────────────┐  │
                     │  │  NLP Pipeline      │  │
                     │  │  spaCy + NLTK      │  │
                     │  └────────────────────┘  │
                     │  ┌────────────────────┐  │
                     │  │  ML Scoring Model  │  │
                     │  │  (trained locally) │  │
                     │  └────────────────────┘  │
                     └──────────┬───────────────┘
                                │
                     ┌──────────▼───────────────┐
                     │     SQLite Database      │
                     │  (essay history + scores)│
                     └──────────────────────────┘
```

---

## Frontend — Electron + React

### Core Framework

| Tool | Version | Purpose |
|---|---|---|
| **Electron** | `^30.0.0` | Desktop app shell (wraps web UI as native app) |
| **React** | `^18.3.0` | UI component framework |
| **Vite** | `^5.0.0` | Fast bundler for React inside Electron |
| **electron-vite** | `^2.0.0` | Vite plugin that handles Electron main + renderer config |

### Styling

| Tool | Purpose |
|---|---|
| **Tailwind CSS v3** | Utility-first styling |
| **shadcn/ui** | Pre-built accessible UI components |
| **Lucide React** | Icon library |
| **Recharts** | Score bar charts and radar chart for criteria |

### Setup

```bash
npm create electron-vite@latest essay-grader -- --template react
cd essay-grader
npm install
npm install tailwindcss @tailwindcss/typography
npm install recharts lucide-react
npx shadcn-ui@latest init
```

### Key UI Screens

```
/src/renderer/
├── pages/
│   ├── Home.jsx          # Essay input + paste area
│   ├── Results.jsx       # Scores, letter grade, feedback
│   └── History.jsx       # Past essays from SQLite
├── components/
│   ├── ScoreCard.jsx     # Per-criterion score display
│   ├── RadarChart.jsx    # Recharts radar for all 4 criteria
│   ├── FeedbackPanel.jsx # Suggestions panel
│   └── Navbar.jsx
└── App.jsx
```

---

## Backend — Python ML Server

The Python backend runs as a **local Flask server** launched by Electron on startup via `child_process.spawn`. It exposes a REST API on `localhost:5050`.

### Libraries

| Library | Version | Purpose |
|---|---|---|
| **Flask** | `^3.0` | Lightweight REST API server |
| **flask-cors** | `^4.0` | Allow Electron renderer to call Python API |
| **gunicorn** | `^22.0` | Production WSGI server (for packaged app) |

### API Endpoints

```
POST /grade
  Body: { "essay": "..." }
  Returns: {
    "structure": { "score": 8, "feedback": "..." },
    "clarity":   { "score": 7, "feedback": "..." },
    "argument":  { "score": 6, "feedback": "..." },
    "grammar":   { "score": 9, "feedback": "..." },
    "overall":   78,
    "grade":     "B+",
    "suggestions": ["...", "..."]
  }

GET  /health        → { "status": "ok" }
GET  /history       → List of past graded essays from SQLite
DELETE /history/:id → Delete a record
```

### Flask App Bootstrap

```python
# server/app.py
from flask import Flask, request, jsonify
from flask_cors import CORS
from grader import grade_essay

app = Flask(__name__)
CORS(app)

@app.route('/grade', methods=['POST'])
def grade():
    data = request.json
    essay = data.get('essay', '')
    if len(essay.split()) < 20:
        return jsonify({'error': 'Essay too short'}), 400
    result = grade_essay(essay)
    return jsonify(result)

if __name__ == '__main__':
    app.run(port=5050, debug=False)
```

---

## ML Model & Training

This is the core of the app. You train a regression/classification model on Kaggle essay data, then save it as a `.pkl` file bundled with the app.

### Model Options (pick one)

| Model | Pros | Cons | Best for |
|---|---|---|---|
| **Ridge Regression** | Fast, interpretable, tiny file | Less accurate | Quick MVP |
| **Random Forest** | Good accuracy, handles features well | ~50MB model | Balanced choice |
| **XGBoost** | Best accuracy on tabular features | Slower to train | Production |
| **DistilBERT (fine-tuned)** | State-of-the-art NLP | Large model (~250MB), slow inference | If you have GPU |

**Recommended for a 1-week build: XGBoost on hand-crafted NLP features.**

### ML Libraries

| Library | Purpose |
|---|---|
| **scikit-learn** | Feature scaling, train/test split, metrics |
| **xgboost** | Gradient boosting regressor (main model) |
| **spaCy** (`en_core_web_sm`) | POS tagging, dependency parsing, NER |
| **nltk** | Sentence tokenization, readability |
| **textstat** | Flesch-Kincaid, readability metrics |
| **language-tool-python** | Grammar error detection (offline Java tool) |
| **joblib** | Save/load trained `.pkl` model files |

### Installation

```bash
pip install scikit-learn xgboost spacy nltk textstat language-tool-python joblib flask flask-cors
python -m spacy download en_core_web_sm
python -m nltk.downloader punkt averaged_perceptron_tagger stopwords
```

---

## Datasets from Kaggle

You need **labelled essays with human scores**. Use these Kaggle datasets:

### Primary Dataset — ASAP (Automated Student Assessment Prize)

| Property | Detail |
|---|---|
| Kaggle URL | `kaggle.com/c/asap-aes` |
| Size | ~13,000 essays |
| Labels | Score per essay (1 prompt has 1 holistic score) |
| Essay sets | 8 different prompts (argumentative, narrative, source-based) |
| Format | `.tsv` files |
| Best for | Training a holistic score predictor |

```bash
kaggle competitions download -c asap-aes
```

### Secondary Dataset — PERSUADE Corpus 2.0

| Property | Detail |
|---|---|
| Kaggle URL | `kaggle.com/datasets/conjuring92/persuade-corpus-2` |
| Size | ~25,996 essays |
| Labels | Holistic score + 6 trait scores (Ideas, Organization, Voice, Word Choice, Sentence Fluency, Conventions) |
| Format | `.csv` |
| Best for | Multi-trait scoring (maps to Structure, Argument, Clarity, Grammar) |

```bash
kaggle datasets download -d conjuring92/persuade-corpus-2
```

> **Trait Mapping from PERSUADE to your 4 criteria:**
> - `Organization` → **Structure**
> - `Voice + Word Choice` → **Clarity**
> - `Ideas` → **Argument**
> - `Conventions + Sentence Fluency` → **Grammar**

### Optional — Essay Feedback (Kaggle 2022)

| Property | Detail |
|---|---|
| Kaggle URL | `kaggle.com/c/feedback-prize-2021` |
| Size | ~15,000 argumentative essays |
| Labels | Discourse elements (claim, evidence, rebuttal etc.) |
| Best for | Structure detection (intro/body/conclusion classifier) |

### Data Loading Example

```python
import pandas as pd

# PERSUADE corpus
df = pd.read_csv('persuade_corpus_2.0.csv')

# Columns we care about:
# essay_text, holistic_essay_score,
# trait1 (Ideas), trait2 (Organization),
# trait3 (Voice), trait4 (WordChoice),
# trait5 (SentenceFluency), trait6 (Conventions)

df = df[['essay_text', 'trait1_score', 'trait2_score',
         'trait3_score', 'trait6_score']].dropna()

# Rename to our criteria
df.columns = ['essay', 'argument', 'structure', 'clarity', 'grammar']
```

---

## NLP & Feature Engineering

Instead of relying on a black-box model, you extract **hand-crafted features** from each essay and feed them to XGBoost. This is interpretable and fast.

### Feature Categories

#### Structure Features
```python
def structure_features(doc, text):
    sentences = list(doc.sents)
    paragraphs = text.strip().split('\n\n')
    return {
        'num_paragraphs': len(paragraphs),
        'has_intro': int(len(paragraphs) >= 1),
        'has_conclusion': int(len(paragraphs) >= 3),
        'avg_paragraph_length': sum(len(p.split()) for p in paragraphs) / max(len(paragraphs), 1),
        'num_sentences': len(sentences),
        'sentence_length_variance': np.var([len(list(s)) for s in sentences])
    }
```

#### Clarity Features
```python
def clarity_features(doc, text):
    return {
        'flesch_reading_ease': textstat.flesch_reading_ease(text),
        'flesch_kincaid_grade': textstat.flesch_kincaid_grade(text),
        'avg_word_length': np.mean([len(t.text) for t in doc if t.is_alpha]),
        'type_token_ratio': len(set(t.lemma_ for t in doc if t.is_alpha)) / max(len(doc), 1),
        'passive_voice_ratio': passive_voice_ratio(doc),
        'transition_word_count': count_transitions(text)
    }
```

#### Argument Features
```python
def argument_features(doc, text):
    claim_words = ['therefore', 'thus', 'because', 'since', 'argue', 'claim', 'believe']
    evidence_words = ['for example', 'for instance', 'according to', 'research shows']
    return {
        'claim_word_count': sum(1 for t in doc if t.lemma_ in claim_words),
        'evidence_phrase_count': sum(text.lower().count(p) for p in evidence_words),
        'named_entity_count': len(doc.ents),
        'num_unique_arguments': len([t for t in doc if t.dep_ == 'nsubj']),
    }
```

#### Grammar Features
```python
import language_tool_python

tool = language_tool_python.LanguageTool('en-US')

def grammar_features(text):
    matches = tool.check(text)
    words = len(text.split())
    return {
        'grammar_error_count': len(matches),
        'grammar_errors_per_100_words': (len(matches) / words) * 100,
        'spelling_errors': sum(1 for m in matches if 'SPELL' in m.ruleId),
        'punctuation_errors': sum(1 for m in matches if 'PUNCT' in m.ruleId),
    }
```

### Training Pipeline

```python
# train.py
import pandas as pd
import numpy as np
import joblib
from xgboost import XGBRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error

df = pd.read_csv('persuade_processed.csv')

CRITERIA = ['structure', 'clarity', 'argument', 'grammar']
models = {}

for criterion in CRITERIA:
    X = df.drop(columns=CRITERIA + ['essay'])
    y = df[criterion]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = XGBRegressor(n_estimators=200, max_depth=5, learning_rate=0.05)
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    rmse = np.sqrt(mean_squared_error(y_test, preds))
    print(f'{criterion} RMSE: {rmse:.3f}')

    models[criterion] = model

joblib.dump(models, 'models/essay_grader_models.pkl')
print('Models saved.')
```

---

## Database

A local **SQLite** database stores essay history — no server needed, file lives on user's machine.

### Library

```bash
pip install sqlalchemy  # Python ORM for SQLite
npm install better-sqlite3  # Optional: query from Electron main process too
```

### Schema

```sql
CREATE TABLE essays (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    essay_text  TEXT NOT NULL,
    word_count  INTEGER,
    structure   REAL,
    clarity     REAL,
    argument    REAL,
    grammar     REAL,
    overall     REAL,
    grade       TEXT,
    graded_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE suggestions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    essay_id    INTEGER REFERENCES essays(id) ON DELETE CASCADE,
    suggestion  TEXT
);
```

### SQLAlchemy Model

```python
# server/models.py
from sqlalchemy import create_engine, Column, Integer, Float, String, Text, DateTime
from sqlalchemy.orm import declarative_base, Session
from datetime import datetime

Base = declarative_base()

class Essay(Base):
    __tablename__ = 'essays'
    id         = Column(Integer, primary_key=True)
    essay_text = Column(Text)
    word_count = Column(Integer)
    structure  = Column(Float)
    clarity    = Column(Float)
    argument   = Column(Float)
    grammar    = Column(Float)
    overall    = Column(Float)
    grade      = Column(String(3))
    graded_at  = Column(DateTime, default=datetime.utcnow)

engine = create_engine('sqlite:///essays.db')
Base.metadata.create_all(engine)
```

---

## IPC — Electron ↔ Python Bridge

Electron's main process spawns the Python Flask server on startup and communicates via HTTP. The renderer (React) calls Electron's IPC, which proxies to Flask.

### main.js — Spawn Python Server

```javascript
// src/main/main.js
const { app, BrowserWindow, ipcMain } = require('electron')
const { spawn } = require('child_process')
const path = require('path')
const fetch = require('node-fetch')

let pyServer = null

function startPythonServer() {
  const serverPath = path.join(__dirname, '../../server/app.py')
  pyServer = spawn('python', [serverPath], { stdio: 'pipe' })

  pyServer.stdout.on('data', d => console.log(`[Python] ${d}`))
  pyServer.stderr.on('data', d => console.error(`[Python ERR] ${d}`))
}

app.whenReady().then(() => {
  startPythonServer()

  // Wait for server to boot, then create window
  setTimeout(() => {
    const win = new BrowserWindow({
      width: 1100, height: 750,
      webPreferences: { preload: path.join(__dirname, 'preload.js') }
    })
    win.loadURL('http://localhost:5173')  // Vite dev server
  }, 2000)
})

// IPC: proxy essay grading calls to Flask
ipcMain.handle('grade-essay', async (_, essay) => {
  const res = await fetch('http://localhost:5050/grade', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ essay })
  })
  return res.json()
})

app.on('will-quit', () => { if (pyServer) pyServer.kill() })
```

### preload.js

```javascript
// src/main/preload.js
const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('api', {
  gradeEssay: (essay) => ipcRenderer.invoke('grade-essay', essay),
})
```

### React Usage

```javascript
// In Results.jsx
const result = await window.api.gradeEssay(essayText)
setScores(result)
```

---

## Project Folder Structure

```
essay-grader/
├── src/
│   ├── main/
│   │   ├── main.js          # Electron main process
│   │   └── preload.js       # IPC bridge
│   └── renderer/
│       ├── pages/
│       │   ├── Home.jsx
│       │   ├── Results.jsx
│       │   └── History.jsx
│       ├── components/
│       └── App.jsx
│
├── server/                  # Python backend
│   ├── app.py               # Flask server
│   ├── grader.py            # Feature extraction + model inference
│   ├── features.py          # NLP feature functions
│   ├── models.py            # SQLAlchemy ORM
│   └── requirements.txt
│
├── models/                  # Trained ML models
│   └── essay_grader_models.pkl
│
├── training/                # Offline — not bundled with app
│   ├── train.py
│   ├── preprocess.py
│   └── data/
│       ├── persuade_corpus_2.0.csv
│       └── asap_aes.tsv
│
├── package.json
├── electron.vite.config.js
└── README.md
```

---

## Full Dependency List

### Node.js (`package.json`)

```json
{
  "dependencies": {
    "react": "^18.3.0",
    "react-dom": "^18.3.0",
    "recharts": "^2.12.0",
    "lucide-react": "^0.383.0",
    "node-fetch": "^3.3.2",
    "better-sqlite3": "^9.6.0"
  },
  "devDependencies": {
    "electron": "^30.0.0",
    "electron-vite": "^2.3.0",
    "vite": "^5.3.0",
    "@vitejs/plugin-react": "^4.3.0",
    "tailwindcss": "^3.4.0",
    "electron-builder": "^24.13.0"
  }
}
```

### Python (`server/requirements.txt`)

```
flask==3.0.3
flask-cors==4.0.1
scikit-learn==1.5.0
xgboost==2.0.3
spacy==3.7.4
nltk==3.8.1
textstat==0.7.3
language-tool-python==2.7.1
sqlalchemy==2.0.30
joblib==1.4.2
numpy==1.26.4
pandas==2.2.2
```

---

## Build & Packaging

### Development

```bash
# Terminal 1 — Start Python server
cd server && python app.py

# Terminal 2 — Start Electron + Vite
npm run dev
```

### Production Build

```bash
# 1. Train model (one-time, on your machine)
cd training && python train.py

# 2. Bundle Python server using PyInstaller
pip install pyinstaller
pyinstaller --onefile server/app.py --add-data "models/:models/"

# 3. Build Electron app
npm run build         # Builds React via Vite
npm run electron:build  # Packages .exe / .dmg / .AppImage
```

### electron-builder config

```json
// package.json
"build": {
  "appId": "com.yourname.essaygrader",
  "productName": "Essay Grader",
  "files": ["dist/**/*", "dist-electron/**/*"],
  "extraResources": [
    { "from": "dist_server/", "to": "server/" },
    { "from": "models/", "to": "models/" }
  ],
  "win":   { "target": "nsis" },
  "mac":   { "target": "dmg" },
  "linux": { "target": "AppImage" }
}
```

---

## Development Roadmap

| Phase | Task | Time Estimate |
|---|---|---|
| **Phase 1** | Set up Electron + Vite + React boilerplate | 1 day |
| **Phase 2** | Download & preprocess Kaggle datasets | 1 day |
| **Phase 3** | Build NLP feature extractor (spaCy + textstat) | 2 days |
| **Phase 4** | Train XGBoost models for all 4 criteria | 1 day |
| **Phase 5** | Build Flask API + SQLite integration | 1 day |
| **Phase 6** | Wire Electron IPC ↔ Flask ↔ React UI | 1 day |
| **Phase 7** | UI polish (results, history, radar chart) | 1 day |
| **Phase 8** | PyInstaller + electron-builder packaging | 1 day |
| **Total** | | **~8 days** |

---

## Notes

- The Python server is **embedded inside the packaged Electron app** via PyInstaller — users do not need Python installed.
- `language-tool-python` downloads a ~200MB Java LanguageTool jar on first run. Bundle it offline to avoid this.
- XGBoost model for 4 criteria typically runs inference in **< 50ms** on any modern CPU.
- PERSUADE corpus is **free for research and educational use** — check license before commercial release.
- For higher accuracy, consider fine-tuning `distilbert-base-uncased` on ASAP/PERSUADE using HuggingFace Transformers — trade-off is a ~250MB model file.

---

*Generated for Electron Essay Grader — Offline · Kaggle-trained · No cloud API*

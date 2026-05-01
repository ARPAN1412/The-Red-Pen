# Essay Grader

Offline Electron 28 desktop app for grading essays with a local React UI, Flask API, SQLite history, and a bundled Python model.

## Stack

- Electron `^28.0.0`
- React `^18.3.0`
- Vite + `electron-vite`
- Tailwind CSS v3 with shadcn-style UI primitives
- Flask + SQLAlchemy + SQLite
- spaCy, NLTK, textstat, XGBoost, scikit-learn

## Project Structure

```text
essay-grader/
├── src/
│   ├── main/
│   │   ├── main.js
│   │   └── preload.js
│   └── renderer/
│       ├── components/
│       ├── lib/
│       ├── pages/
│       ├── App.jsx
│       ├── index.html
│       ├── main.jsx
│       └── styles.css
├── server/
│   ├── app.py
│   ├── features.py
│   ├── grader.py
│   ├── model_bundle.py
│   ├── models.py
│   └── requirements.txt
├── models/
│   └── essay_grader_models.pkl
├── training/
│   ├── preprocess.py
│   ├── train.py
│   └── data/
├── scripts/
│   └── create_demo_model.py
├── electron.vite.config.js
├── package.json
└── essay_grader_electron_techstack.md
```

## Local Setup

1. Install Node dependencies:

```bash
npm install
```

2. Create an optional lightweight runtime environment:

```bash
python -m venv .venv
```

3. Create a training-capable Python environment:

```bash
py -3.12 -m venv .venv-ml
.\.venv-ml\Scripts\python.exe -m pip install -r server/requirements.txt
.\.venv-ml\Scripts\python.exe -m pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.7.1/en_core_web_sm-3.7.1-py3-none-any.whl
.\.venv-ml\Scripts\python.exe -m nltk.downloader punkt averaged_perceptron_tagger stopwords
```

4. Generate the bundled demo model so the app can run before full training:

```bash
npm run model:demo
```

5. Start the desktop app:

```bash
npm run dev
```

The Electron main process will launch the Python server automatically and proxy grading requests over IPC.

## API

- `POST /grade`
- `GET /health`
- `GET /history`
- `DELETE /history/<id>`

The Flask server listens on `127.0.0.1:5050`.

## Training With Kaggle Data

Download the datasets into `training/data/` and train the bundle:

```bash
npm run datasets:download
npm run train
```

That replaces the demo model in `models/essay_grader_models.pkl` with a trained multi-criterion bundle.

The current pipeline now combines two supervised essay sources:

- `ASAP++` as the primary large trait-labelled corpus, saved locally to `training/data/asap_plus_plus.csv`
- `ASAP AES` set `7` and `8` trait labels from `training/data/asap_aes.tsv`

The mapped app criteria are:

- `structure`
- `clarity`
- `argument`
- `grammar`

The trainer uses all available labels per criterion instead of discarding partially-labelled rows. That means the current local bundle was trained from `11,909` processed essays, including `9,617` ASAP++ rows and `2,292` ASAP rows.

The downloaded PERSUADE file is also retained locally and summarized into `training/data/persuade_discourse_summary.csv` for discourse-aware analysis, because the public mirror available to this project exposes holistic/discourse annotations rather than the six ready-made trait score columns shown in the original planning markdown.

## Build And Packaging

1. Train or generate a model.
2. Bundle the Python server with PyInstaller:

```bash
pyinstaller --onefile server/app.py --add-data "models/:models/"
```

3. Copy the bundled server into `dist_server/`.
4. Build the renderer and Electron app:

```bash
npm run build
npm run electron:build
```

`electron-builder` is configured to package:

- `dist/`
- `dist-electron/`
- `dist_server/`
- `models/`

## Notes

- `language-tool-python` is wired in, but it is only enabled when `ESSAY_GRADER_ENABLE_LANG_TOOL=1` or `LANGUAGETOOL_HOME` is set. This keeps first-run behavior predictable until the offline LanguageTool assets are bundled.
- SQLite history is stored in Electron's `userData` directory at runtime.
- The repo includes a lightweight demo model so the app works before real dataset training.
- The checked-in scripts prefer `.venv-ml` automatically for download, training, and backend startup, then fall back to `.venv` if needed.

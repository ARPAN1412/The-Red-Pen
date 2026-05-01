"""Build the Flask grading server into a standalone exe via PyInstaller.

Highly optimised: only collects modules actually used at runtime.
Avoids --collect-all for transformers/torch (which adds 500+ unused models).
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DIST_DIR = PROJECT_ROOT / "dist_server"
WORK_DIR = PROJECT_ROOT / "build" / "pyinstaller" / "work"
SPEC_DIR = PROJECT_ROOT / "build" / "pyinstaller" / "spec"
ICON_PATH = PROJECT_ROOT / "build" / "icon.ico"
SERVER_ENTRY = PROJECT_ROOT / "server" / "app.py"
MODELS_DIR = PROJECT_ROOT / "models"


def reset_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def copy_models(dest: Path) -> None:
    """Copy trained models next to the exe so the server can find them."""
    models_dest = dest / "models"
    if MODELS_DIR.exists():
        shutil.copytree(MODELS_DIR, models_dest, dirs_exist_ok=True)
        print(f"[OK] Copied models to {models_dest}")
    else:
        print("[WARN] No models directory found")


def main() -> None:
    if not SERVER_ENTRY.exists():
        raise FileNotFoundError(f"Server entry not found at {SERVER_ENTRY}")

    icon_args = ["--icon", str(ICON_PATH)] if ICON_PATH.exists() else []

    reset_dir(DIST_DIR)
    reset_dir(WORK_DIR)
    reset_dir(SPEC_DIR)

    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--name", "app",
        *icon_args,
        "--distpath", str(DIST_DIR),
        "--workpath", str(WORK_DIR),
        "--specpath", str(SPEC_DIR),

        # ===== HIDDEN IMPORTS (only what we actually use) =====
        # Flask + API
        "--hidden-import", "flask",
        "--hidden-import", "flask_cors",
        "--hidden-import", "sqlalchemy",
        "--hidden-import", "sqlalchemy.dialects.sqlite",
        "--hidden-import", "joblib",

        # Data science
        "--hidden-import", "pandas",
        "--hidden-import", "numpy",
        "--hidden-import", "scipy",
        "--hidden-import", "scipy.sparse",
        "--hidden-import", "scipy.special",

        # Sklearn
        "--hidden-import", "sklearn",
        "--hidden-import", "sklearn.utils._cython_blas",
        "--hidden-import", "sklearn.neighbors._typedefs",
        "--hidden-import", "sklearn.neighbors._quad_tree",
        "--hidden-import", "sklearn.tree._utils",
        "--hidden-import", "sklearn.ensemble",
        "--hidden-import", "sklearn.ensemble._forest",
        "--hidden-import", "sklearn.ensemble._gb",
        "--hidden-import", "sklearn.linear_model",
        "--hidden-import", "sklearn.pipeline",
        "--hidden-import", "sklearn.preprocessing",
        "--hidden-import", "sklearn.decomposition",
        "--hidden-import", "sklearn.feature_extraction.text",

        # XGBoost
        "--hidden-import", "xgboost",
        "--hidden-import", "xgboost.core",
        "--hidden-import", "xgboost.sklearn",

        # NLP
        "--hidden-import", "textstat",
        "--hidden-import", "spacy",

        # Torch (CPU only) — specific imports, NOT --collect-all
        "--hidden-import", "torch",
        "--hidden-import", "torch.nn",
        "--hidden-import", "torch.nn.functional",
        "--hidden-import", "torch.utils.data",

        # Transformers — ONLY DistilBert and Bert (for MiniLM)
        "--hidden-import", "transformers",
        "--hidden-import", "transformers.models.distilbert",
        "--hidden-import", "transformers.models.bert",
        "--hidden-import", "transformers.tokenization_utils_base",
        "--hidden-import", "transformers.tokenization_utils_fast",

        # Sentence-transformers
        "--hidden-import", "sentence_transformers",

        # Supporting libs
        "--hidden-import", "huggingface_hub",
        "--hidden-import", "tokenizers",
        "--hidden-import", "safetensors",
        "--hidden-import", "accelerate",
        "--hidden-import", "pickle",
        "--hidden-import", "csv",

        # ===== COLLECT FULL PACKAGES (only those that NEED data) =====
        # Spacy + its C extensions + language model
        "--collect-all", "spacy",
        "--collect-all", "thinc",
        "--collect-all", "srsly",
        "--collect-all", "catalogue",
        "--collect-all", "preshed",
        "--collect-all", "cymem",
        "--collect-all", "blis",
        "--collect-all", "en_core_web_sm",

        # XGBoost needs its DLLs
        "--collect-all", "xgboost",

        # Textstat needs data files
        "--collect-all", "textstat",

        # Sentence-transformers (small package, ok to collect all)
        "--collect-all", "sentence_transformers",

        # Sklearn and scipy — submodules + data only
        "--collect-submodules", "sklearn",
        "--collect-data", "sklearn",
        "--collect-submodules", "scipy",
        "--collect-data", "scipy",

        # Torch — needs data for CPU kernels, but NOT --collect-all
        "--collect-data", "torch",

        # Tokenizers needs Rust binaries
        "--collect-all", "tokenizers",
        "--collect-data", "safetensors",

        # ===== EXCLUDE HEAVY UNUSED MODULES =====
        # CUDA / GPU — we're CPU only
        "--exclude-module", "torch.cuda",
        "--exclude-module", "torch.distributed",
        "--exclude-module", "torch._inductor",
        "--exclude-module", "torch._dynamo",
        "--exclude-module", "torch._functorch",
        "--exclude-module", "torch.testing",
        "--exclude-module", "torch.utils.tensorboard",
        "--exclude-module", "caffe2",

        # Transformers — exclude ALL the model architectures we don't use
        # (we only need bert + distilbert, NOT 500+ other models)
        "--exclude-module", "transformers.models.llama",
        "--exclude-module", "transformers.models.gpt2",
        "--exclude-module", "transformers.models.gpt_neo",
        "--exclude-module", "transformers.models.t5",
        "--exclude-module", "transformers.models.whisper",
        "--exclude-module", "transformers.models.clip",
        "--exclude-module", "transformers.models.vit",
        "--exclude-module", "transformers.models.wav2vec2",
        "--exclude-module", "transformers.models.stable_diffusion",
        "--exclude-module", "transformers.testing_utils",

        # Test suites
        "--exclude-module", "scipy.stats.tests",
        "--exclude-module", "scipy.special.tests",
        "--exclude-module", "scipy.linalg.tests",
        "--exclude-module", "scipy.sparse.tests",
        "--exclude-module", "scipy.optimize.tests",
        "--exclude-module", "sklearn.tests",
        "--exclude-module", "xgboost.testing",

        # GUI / notebook / unused
        "--exclude-module", "pytest",
        "--exclude-module", "tkinter",
        "--exclude-module", "_tkinter",
        "--exclude-module", "matplotlib",
        "--exclude-module", "IPython",
        "--exclude-module", "notebook",
        "--exclude-module", "PIL",
        "--exclude-module", "cv2",
        "--exclude-module", "triton",

        # ===== PATHS =====
        "--paths", str(PROJECT_ROOT / "server"),
        str(SERVER_ENTRY),
    ]

    print("=" * 60)
    print("Building Essay Grader server executable (CPU-only)")
    print("=" * 60)
    subprocess.run(command, cwd=PROJECT_ROOT, check=True)

    # Copy trained models into the dist folder
    app_dist = DIST_DIR / "app"
    copy_models(app_dist)

    exe_path = app_dist / "app.exe"
    if exe_path.exists():
        total = sum(f.stat().st_size for f in app_dist.rglob("*") if f.is_file())
        print(f"\n{'=' * 60}")
        print(f"[OK] Built server executable at {exe_path}")
        print(f"   Size: {exe_path.stat().st_size / (1024 * 1024):.1f} MB")
        print(f"   Total dist size: {total / (1024 ** 3):.2f} GB")
        print("=" * 60)
    else:
        print(f"\n[FAIL] Expected exe not found at {exe_path}")
        sys.exit(1)


if __name__ == "__main__":
    main()

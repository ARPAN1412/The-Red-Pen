from __future__ import annotations

import pickle
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SERVER_DIR = PROJECT_ROOT / "server"
if str(SERVER_DIR) not in sys.path:
  sys.path.insert(0, str(SERVER_DIR))

from features import FEATURE_COLUMNS
from model_bundle import build_demo_bundle


def main() -> None:
  model_dir = PROJECT_ROOT / "models"
  model_dir.mkdir(parents=True, exist_ok=True)

  bundle = build_demo_bundle(FEATURE_COLUMNS)
  output_path = model_dir / "essay_grader_models.pkl"

  with output_path.open("wb") as handle:
    pickle.dump(bundle, handle)

  print(f"Demo model bundle written to {output_path}")


if __name__ == "__main__":
  main()

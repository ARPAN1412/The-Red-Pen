from __future__ import annotations

import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
  sys.path.insert(0, str(PROJECT_ROOT))

from server.features import FEATURE_COLUMNS

try:
  from xgboost import XGBRegressor
except Exception:
  XGBRegressor = None

CRITERIA = ["structure", "clarity", "argument", "grammar"]
DATA_PATH = Path(__file__).resolve().parent / "data" / "essay_training_processed.csv"
PERSUADE_SUMMARY_PATH = Path(__file__).resolve().parent / "data" / "persuade_discourse_summary.csv"
MODEL_PATH = PROJECT_ROOT / "models" / "essay_grader_models.pkl"


def build_estimator():
  if XGBRegressor is not None:
    return (
      "xgboost",
      XGBRegressor(
        n_estimators=200,
        max_depth=5,
        learning_rate=0.05,
        objective="reg:squarederror",
        subsample=0.9,
        colsample_bytree=0.9,
        random_state=42
      )
    )

  return (
    "random-forest-fallback",
    RandomForestRegressor(
      n_estimators=300,
      min_samples_leaf=2,
      random_state=42
    )
  )


def main() -> None:
  if not DATA_PATH.exists():
    raise FileNotFoundError(
      f"Processed dataset not found at {DATA_PATH}. Run training/preprocess.py first."
    )

  dataframe = pd.read_csv(DATA_PATH)
  feature_columns = [column for column in FEATURE_COLUMNS if column in dataframe.columns]

  models = {}
  metrics = {}
  estimator_name = "unknown"
  criterion_row_counts = {}

  for criterion in CRITERIA:
    criterion_frame = dataframe.dropna(subset=[criterion]).copy()
    if criterion_frame.empty:
      raise RuntimeError(f"No labelled rows available for criterion '{criterion}'.")

    criterion_row_counts[criterion] = int(len(criterion_frame))
    X = criterion_frame[feature_columns]
    y = criterion_frame[criterion]

    X_train, X_test, y_train, y_test = train_test_split(
      X, y, test_size=0.2, random_state=42
    )

    estimator_name, estimator = build_estimator()
    estimator.fit(X_train, y_train)

    predictions = estimator.predict(X_test)
    rmse = float(np.sqrt(mean_squared_error(y_test, predictions)))
    print(f"{criterion} RMSE: {rmse:.3f}")

    models[criterion] = estimator
    metrics[criterion] = {
      "rmse": rmse,
      "training_rows": int(len(criterion_frame)),
      "target_min": float(y.min()),
      "target_max": float(y.max()),
      "target_mean": float(y.mean())
    }

  metadata = {
    "mode": "trained",
    "estimator": estimator_name,
    "criteria": CRITERIA,
    "metrics": metrics,
    "training_rows": int(len(dataframe)),
    "criterion_row_counts": criterion_row_counts,
    "sources": {
      "asap_processed_path": str(DATA_PATH),
      "persuade_summary_path": str(PERSUADE_SUMMARY_PATH),
      "persuade_summary_exists": PERSUADE_SUMMARY_PATH.exists()
    }
  }

  MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
  joblib.dump(
    {
      "criteria_models": models,
      "feature_columns": feature_columns,
      "metadata": metadata
    },
    MODEL_PATH
  )
  print(f"Models saved to {MODEL_PATH}")


if __name__ == "__main__":
  main()

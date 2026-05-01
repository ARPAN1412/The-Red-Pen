from __future__ import annotations

import csv
import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
  sys.path.insert(0, str(PROJECT_ROOT))

from server.features import FEATURE_COLUMNS, extract_features

DATA_DIR = Path(__file__).resolve().parent / "data"
ASAP_PATH = DATA_DIR / "asap_aes.tsv"
ASAP_PLUS_PLUS_PATH = DATA_DIR / "asap_plus_plus.csv"
PERSUADE_PATH = DATA_DIR / "persuade_corpus_2.0.csv"
TRAINING_OUTPUT_PATH = DATA_DIR / "essay_training_processed.csv"
PERSUADE_SUMMARY_PATH = DATA_DIR / "persuade_discourse_summary.csv"
CRITERIA = ["structure", "clarity", "argument", "grammar"]


def rescale_score(score: float, minimum: float, maximum: float) -> float:
  if pd.isna(score):
    return float("nan")
  if maximum <= minimum:
    return 5.0
  return 1.0 + (9.0 * ((float(score) - minimum) / (maximum - minimum)))


def mean_available(values: list[float]) -> float:
  present = [float(value) for value in values if not pd.isna(value)]
  if not present:
    return float("nan")
  return float(sum(present) / len(present))


def asap_trait_average(row: pd.Series, trait_number: int) -> float:
  columns = [f"rater1_trait{trait_number}", f"rater2_trait{trait_number}", f"rater3_trait{trait_number}"]
  return mean_available([row.get(column) for column in columns])


def build_asap_targets(row: pd.Series) -> dict[str, float] | None:
  essay_set = int(row["essay_set"])
  if essay_set == 7:
    raw_scores = {
      "argument": asap_trait_average(row, 1),
      "structure": asap_trait_average(row, 2),
      "clarity": asap_trait_average(row, 3),
      "grammar": asap_trait_average(row, 4)
    }
    rubric_min, rubric_max = 0.0, 3.0
  elif essay_set == 8:
    raw_scores = {
      "argument": asap_trait_average(row, 1),
      "structure": asap_trait_average(row, 2),
      "clarity": mean_available([asap_trait_average(row, 3), asap_trait_average(row, 4)]),
      "grammar": mean_available([asap_trait_average(row, 5), asap_trait_average(row, 6)])
    }
    rubric_min, rubric_max = 1.0, 6.0
  else:
    return None

  scaled_scores = {
    criterion: rescale_score(score, rubric_min, rubric_max)
    for criterion, score in raw_scores.items()
  }
  if any(pd.isna(score) for score in scaled_scores.values()):
    return None
  return scaled_scores


def build_asap_training_rows() -> list[dict[str, object]]:
  if not ASAP_PATH.exists():
    raise FileNotFoundError(f"Expected dataset at {ASAP_PATH}")

  dataframe = pd.read_csv(
    ASAP_PATH,
    sep="\t",
    encoding="latin1",
    quoting=csv.QUOTE_NONE,
    on_bad_lines="skip"
  )

  labelled_rows = dataframe[dataframe["essay_set"].isin([7, 8])].copy()
  records: list[dict[str, object]] = []

  for _, row in labelled_rows.iterrows():
    targets = build_asap_targets(row)
    if targets is None:
      continue

    essay = str(row.get("essay", "")).strip()
    if not essay:
      continue

    record = {
      "essay": essay,
      "source_dataset": "asap",
      "essay_set": int(row["essay_set"])
    }
    record.update(targets)
    records.append(record)

  return records


def compute_trait_bounds(dataframe: pd.DataFrame, trait_columns: list[str]) -> dict[tuple[int, str], tuple[float, float]]:
  bounds: dict[tuple[int, str], tuple[float, float]] = {}
  for essay_set, group in dataframe.groupby("essay_set"):
    for column in trait_columns:
      values = pd.to_numeric(group[column], errors="coerce").dropna()
      if values.empty:
        continue
      bounds[(int(essay_set), column)] = (float(values.min()), float(values.max()))
  return bounds


def normalize_trait_score(
  row: pd.Series,
  column: str,
  trait_bounds: dict[tuple[int, str], tuple[float, float]]
) -> float:
  essay_set = int(row["essay_set"])
  bounds = trait_bounds.get((essay_set, column))
  if bounds is None:
    return float("nan")
  return rescale_score(pd.to_numeric(row.get(column), errors="coerce"), bounds[0], bounds[1])


def build_asap_plus_plus_targets(
  row: pd.Series,
  trait_bounds: dict[tuple[int, str], tuple[float, float]]
) -> dict[str, float]:
  content = normalize_trait_score(row, "Content", trait_bounds)
  organization = normalize_trait_score(row, "Organization", trait_bounds)
  word_choice = normalize_trait_score(row, "Word Choice", trait_bounds)
  sentence_fluency = normalize_trait_score(row, "Sentence Fluency", trait_bounds)
  conventions = normalize_trait_score(row, "Conventions", trait_bounds)
  prompt_adherence = normalize_trait_score(row, "Prompt Adherence", trait_bounds)
  language = normalize_trait_score(row, "Language", trait_bounds)
  narrativity = normalize_trait_score(row, "Narrativity", trait_bounds)

  return {
    "argument": mean_available([content, prompt_adherence]),
    "structure": mean_available([organization, narrativity]),
    "clarity": mean_available([word_choice, language]),
    "grammar": mean_available([sentence_fluency, conventions])
  }


def build_asap_plus_plus_training_rows() -> list[dict[str, object]]:
  if not ASAP_PLUS_PLUS_PATH.exists():
    raise FileNotFoundError(f"Expected dataset at {ASAP_PLUS_PLUS_PATH}")

  dataframe = pd.read_csv(ASAP_PLUS_PLUS_PATH, low_memory=False)
  trait_columns = [
    "Content",
    "Organization",
    "Word Choice",
    "Sentence Fluency",
    "Conventions",
    "Prompt Adherence",
    "Language",
    "Narrativity"
  ]
  trait_bounds = compute_trait_bounds(dataframe, trait_columns)
  records: list[dict[str, object]] = []

  for _, row in dataframe.iterrows():
    essay = str(row.get("essay", "")).strip()
    if not essay:
      continue

    targets = build_asap_plus_plus_targets(row, trait_bounds)
    if all(pd.isna(value) for value in targets.values()):
      continue

    record = {
      "essay": essay,
      "source_dataset": "asap-plus-plus",
      "essay_set": int(row["essay_set"])
    }
    record.update(targets)
    records.append(record)

  return records


def attach_features(records: list[dict[str, object]]) -> pd.DataFrame:
  enriched_rows: list[dict[str, object]] = []

  for index, record in enumerate(records, start=1):
    feature_map = extract_features(str(record["essay"]))
    enriched = dict(record)
    enriched.update({column: feature_map[column] for column in FEATURE_COLUMNS})
    enriched_rows.append(enriched)

    if index % 100 == 0:
      print(f"Extracted features for {index} essays...")

  if not enriched_rows:
    raise RuntimeError("No essays were processed for training.")

  return pd.DataFrame(enriched_rows)


def summarize_persuade_discourse() -> pd.DataFrame:
  if not PERSUADE_PATH.exists():
    raise FileNotFoundError(f"Expected dataset at {PERSUADE_PATH}")

  dataframe = pd.read_csv(PERSUADE_PATH, low_memory=False)
  essay_id_column = "essay_id_comp" if "essay_id_comp" in dataframe.columns else "essay_id"
  grouped = dataframe.groupby(essay_id_column, dropna=False)

  summary_rows: list[dict[str, object]] = []
  for essay_id, group in grouped:
    discourse_types = group["discourse_type"].fillna("Unknown")
    effectiveness = group["discourse_effectiveness"].fillna("Unscored")
    full_text = str(group["full_text"].dropna().iloc[0]).strip() if group["full_text"].notna().any() else ""
    holistic = pd.to_numeric(group["holistic_essay_score"], errors="coerce").dropna()

    summary_rows.append(
      {
        "essay_id": essay_id,
        "essay": full_text,
        "holistic_essay_score": float(holistic.iloc[0]) if not holistic.empty else float("nan"),
        "essay_word_count": pd.to_numeric(group["essay_word_count"], errors="coerce").dropna().iloc[0]
        if group["essay_word_count"].notna().any() else float("nan"),
        "lead_count": float((discourse_types == "Lead").sum()),
        "position_count": float((discourse_types == "Position").sum()),
        "claim_count": float((discourse_types == "Claim").sum()),
        "counterclaim_count": float((discourse_types == "Counterclaim").sum()),
        "rebuttal_count": float((discourse_types == "Rebuttal").sum()),
        "evidence_count": float((discourse_types == "Evidence").sum()),
        "concluding_statement_count": float((discourse_types == "Concluding Statement").sum()),
        "effective_discourse_count": float((effectiveness == "Effective").sum()),
        "adequate_discourse_count": float((effectiveness == "Adequate").sum()),
        "ineffective_discourse_count": float((effectiveness == "Ineffective").sum())
      }
    )

  if not summary_rows:
    raise RuntimeError("No PERSUADE essays were summarized.")

  return pd.DataFrame(summary_rows)


def main() -> None:
  asap_plus_plus_records = build_asap_plus_plus_training_rows()
  asap_records = build_asap_training_rows()
  combined_records = asap_plus_plus_records + asap_records

  training_frame = attach_features(combined_records)
  persuade_summary = summarize_persuade_discourse()

  TRAINING_OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
  training_frame.to_csv(TRAINING_OUTPUT_PATH, index=False)
  persuade_summary.to_csv(PERSUADE_SUMMARY_PATH, index=False)

  source_counts = training_frame["source_dataset"].value_counts().to_dict()
  print(f"Training dataset saved to {TRAINING_OUTPUT_PATH} ({len(training_frame)} rows)")
  print(f"Training rows by source: {source_counts}")
  print(f"PERSUADE summary saved to {PERSUADE_SUMMARY_PATH} ({len(persuade_summary)} rows)")


if __name__ == "__main__":
  main()

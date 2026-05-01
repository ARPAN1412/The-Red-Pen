from __future__ import annotations

import re
import shutil
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

try:
  from datasets import load_dataset
except Exception:
  load_dataset = None

DATA_DIR = Path(__file__).resolve().parent / "data"

PERSUADE_FILE_ID = "13phHyDzIsb0MHyJr6q-B-qIa9P2tM135"
PERSUADE_PAGE_URL = (
  f"https://drive.google.com/uc?export=download&id={PERSUADE_FILE_ID}"
)
PERSUADE_OUTPUT = DATA_DIR / "persuade_corpus_2.0.csv"

ASAP_URL = (
  "https://huggingface.co/datasets/TasfiaS/ASAP-AES/resolve/main/"
  "training_set_rel3.tsv?download=true"
)
ASAP_OUTPUT = DATA_DIR / "asap_aes.tsv"

ASAP_PLUS_PLUS_OUTPUT = DATA_DIR / "asap_plus_plus.csv"
ASAP_PLUS_PLUS_DATASET = "nlpatunt/D_ASAP_plus_plus"


def download_file(url: str, destination: Path) -> None:
  destination.parent.mkdir(parents=True, exist_ok=True)
  with urllib.request.urlopen(url) as response, destination.open("wb") as target:
    shutil.copyfileobj(response, target)


def resolve_google_drive_download_url(page_url: str) -> str:
  with urllib.request.urlopen(page_url) as response:
    html = response.read().decode("utf-8", errors="ignore")

  action_match = re.search(r'<form id="download-form" action="([^"]+)"', html)
  if not action_match:
    raise RuntimeError("Could not locate Google Drive download form.")

  action_url = action_match.group(1)
  fields = dict(re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)">', html))
  if not fields:
    raise RuntimeError("Could not extract Google Drive download form fields.")

  query = urllib.parse.urlencode(fields)
  return f"{action_url}?{query}"


def download_asap_plus_plus(destination: Path) -> None:
  if load_dataset is None:
    raise RuntimeError(
      "The 'datasets' package is required to download ASAP++. Install training dependencies first."
    )

  frames = []
  for split in ("train", "validation", "test"):
    dataset = load_dataset(ASAP_PLUS_PLUS_DATASET, split=split)
    frame = dataset.to_pandas()
    frame["split"] = split
    frames.append(frame)

  combined = pd.concat(frames, ignore_index=True)
  destination.parent.mkdir(parents=True, exist_ok=True)
  combined.to_csv(destination, index=False)
  print(f"Saved {destination.name} with {len(combined)} essays")


def main() -> None:
  print(f"Downloading PERSUADE 2.0 to {PERSUADE_OUTPUT}...")
  persuade_url = resolve_google_drive_download_url(PERSUADE_PAGE_URL)
  download_file(persuade_url, PERSUADE_OUTPUT)
  print(f"Saved {PERSUADE_OUTPUT.name}")

  print(f"Downloading ASAP AES to {ASAP_OUTPUT}...")
  download_file(ASAP_URL, ASAP_OUTPUT)
  print(f"Saved {ASAP_OUTPUT.name}")

  print(f"Downloading ASAP++ to {ASAP_PLUS_PLUS_OUTPUT}...")
  download_asap_plus_plus(ASAP_PLUS_PLUS_OUTPUT)


if __name__ == "__main__":
  main()

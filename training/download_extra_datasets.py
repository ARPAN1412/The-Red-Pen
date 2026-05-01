"""Download additional Kaggle datasets for enhanced training.

Datasets:
- Feedback Prize 3 (Kaggle 2022) — argument quality scoring
- CommonLit Readability (Kaggle) — fine-grained readability

Note: TOEFL11 and ArgMine require separate manual download.
"""

from __future__ import annotations

from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"

try:
    from datasets import load_dataset
except Exception:
    load_dataset = None

try:
    import pandas as pd
except Exception:
    pd = None


def download_feedback_prize() -> None:
    """Download Feedback Prize Effectiveness dataset from HuggingFace."""
    if load_dataset is None:
        print("ERROR: 'datasets' package required. Run: pip install datasets")
        return

    output_path = DATA_DIR / "feedback_prize_effectiveness.csv"
    if output_path.exists():
        print(f"Already exists: {output_path}")
        return

    print("Downloading Feedback Prize Effectiveness...")
    try:
        dataset = load_dataset("JetBrains-Research/feedback-prize-effectiveness", split="train")
        df = dataset.to_pandas()
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False)
        print(f"Saved to {output_path} ({len(df)} rows)")
    except Exception as e:
        print(f"Could not download Feedback Prize: {e}")


def download_commonlit_readability() -> None:
    """Download CommonLit Readability dataset from HuggingFace."""
    if load_dataset is None:
        print("ERROR: 'datasets' package required. Run: pip install datasets")
        return

    output_path = DATA_DIR / "commonlit_readability.csv"
    if output_path.exists():
        print(f"Already exists: {output_path}")
        return

    print("Downloading CommonLit Readability...")
    try:
        dataset = load_dataset("liweili/c-RLFT", split="train")
        df = dataset.to_pandas()
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False)
        print(f"Saved to {output_path} ({len(df)} rows)")
    except Exception as e:
        print(f"Could not download CommonLit: {e}")
        print("Alternative: Download manually from https://www.kaggle.com/c/commonlitreadabilityprize/data")


def main() -> None:
    print("=" * 60)
    print("Downloading Additional Training Datasets")
    print("=" * 60)

    download_feedback_prize()
    download_commonlit_readability()

    print("\n--- Manual Downloads Required ---")
    print("TOEFL11 Corpus:")
    print("  Download from: https://catalog.ldc.upenn.edu/LDC2014T06")
    print("  Place in: training/data/toefl11/")
    print()
    print("ArgMine (IBM Debater):")
    print("  Download from: https://research.ibm.com/haifa/dept/vst/debating_data.shtml")
    print("  Place in: training/data/argmine/")
    print()
    print("Done!")


if __name__ == "__main__":
    main()

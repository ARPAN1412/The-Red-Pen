"""DistilBERT fine-tuning script for essay scoring.

Multi-task learning: one DistilBERT encoder → 4 regression heads
(structure, clarity, argument, grammar).

Optimised for 4GB VRAM using:
- fp16 mixed precision (-40-50% VRAM)
- Gradient checkpointing (-20% VRAM)
- batch_size=1 + gradient_accumulation_steps=16 (simulates batch=16)

Expected VRAM usage: ~2.8–3.2 GB
Expected training time: 2-4 hours on 4GB GPU
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.cuda.amp import GradScaler, autocast
from torch.utils.data import DataLoader, Dataset
from transformers import DistilBertModel, DistilBertTokenizer

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

CRITERIA = ["structure", "clarity", "argument", "grammar"]
DATA_PATH = PROJECT_ROOT / "training" / "data" / "essay_training_processed.csv"
MODEL_SAVE_PATH = PROJECT_ROOT / "models" / "distilbert_essay_scorer"

# Training hyperparameters (optimised for CPU training)
BATCH_SIZE = 2
GRADIENT_ACCUMULATION_STEPS = 8  # Effective batch = 16
LEARNING_RATE = 3e-5
NUM_EPOCHS = 2
MAX_SEQ_LENGTH = 256  # Shorter for CPU speed
MAX_TRAIN_SAMPLES = 500  # Subset for CPU feasibility
WARMUP_RATIO = 0.1


class EssayDataset(Dataset):
    """PyTorch dataset for essay scoring."""

    def __init__(self, texts: list[str], labels: np.ndarray, tokenizer, max_length: int = 512):
        self.texts = texts
        self.labels = labels
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        text = str(self.texts[idx])
        encoding = self.tokenizer(
            text,
            max_length=self.max_length,
            padding="max_length",
            truncation=True,
            return_tensors="pt",
        )
        return {
            "input_ids": encoding["input_ids"].squeeze(0),
            "attention_mask": encoding["attention_mask"].squeeze(0),
            "labels": torch.tensor(self.labels[idx], dtype=torch.float32),
        }


class MultiTaskEssayScorer(nn.Module):
    """DistilBERT with 4 regression heads for multi-task essay scoring."""

    def __init__(self, model_name: str = "distilbert-base-uncased", num_criteria: int = 4):
        super().__init__()
        self.encoder = DistilBertModel.from_pretrained(model_name)
        # Only use gradient checkpointing on GPU — it slows down CPU
        if torch.cuda.is_available():
            self.encoder.gradient_checkpointing_enable()

        hidden_size = self.encoder.config.hidden_size
        self.dropout = nn.Dropout(0.1)
        self.heads = nn.ModuleList([
            nn.Sequential(
                nn.Linear(hidden_size, 128),
                nn.ReLU(),
                nn.Dropout(0.1),
                nn.Linear(128, 1),
            )
            for _ in range(num_criteria)
        ])

    def forward(self, input_ids, attention_mask):
        outputs = self.encoder(input_ids=input_ids, attention_mask=attention_mask)
        cls_output = outputs.last_hidden_state[:, 0, :]  # [CLS] token
        cls_output = self.dropout(cls_output)

        predictions = [head(cls_output).squeeze(-1) for head in self.heads]
        return torch.stack(predictions, dim=1)  # (batch, num_criteria)


def load_training_data() -> tuple[list[str], np.ndarray]:
    """Load and prepare training data."""
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Processed dataset not found at {DATA_PATH}.\n"
            "Run 'npm run preprocess' first."
        )

    df = pd.read_csv(DATA_PATH)

    # Filter rows that have all 4 criteria labels
    df = df.dropna(subset=CRITERIA)
    if df.empty:
        raise RuntimeError("No rows with all criteria labels found.")

    # Shuffle and limit for CPU training feasibility
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)
    if MAX_TRAIN_SAMPLES and len(df) > MAX_TRAIN_SAMPLES:
        print(f"Subsampling from {len(df)} to {MAX_TRAIN_SAMPLES} essays for CPU training")
        df = df.head(MAX_TRAIN_SAMPLES)

    texts = df["essay"].tolist()
    labels = df[CRITERIA].values.astype(np.float32)

    print(f"Using {len(texts)} essays with all 4 criteria labels")
    return texts, labels


def train():
    """Main training loop."""
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Training device: {device}")

    if device.type == "cuda":
        vram_gb = torch.cuda.get_device_properties(0).total_mem / (1024 ** 3)
        print(f"GPU: {torch.cuda.get_device_name(0)} ({vram_gb:.1f} GB VRAM)")
        if vram_gb < 3.5:
            print("WARNING: Less than 3.5 GB VRAM — training may fail. Consider CPU fallback.")

    # Load data
    texts, labels = load_training_data()

    # Split train/val (80/20)
    split_idx = int(len(texts) * 0.8)
    train_texts, val_texts = texts[:split_idx], texts[split_idx:]
    train_labels, val_labels = labels[:split_idx], labels[split_idx:]

    # Tokenizer
    tokenizer = DistilBertTokenizer.from_pretrained("distilbert-base-uncased")

    # Datasets
    train_dataset = EssayDataset(train_texts, train_labels, tokenizer, MAX_SEQ_LENGTH)
    val_dataset = EssayDataset(val_texts, val_labels, tokenizer, MAX_SEQ_LENGTH)

    train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_dataset, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)

    # Model
    model = MultiTaskEssayScorer("distilbert-base-uncased", num_criteria=len(CRITERIA))
    model.to(device)

    # Optimizer
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=0.01)

    # Learning rate scheduler with warmup
    total_steps = len(train_loader) * NUM_EPOCHS // GRADIENT_ACCUMULATION_STEPS
    warmup_steps = int(total_steps * WARMUP_RATIO)

    def lr_lambda(current_step):
        if current_step < warmup_steps:
            return float(current_step) / float(max(1, warmup_steps))
        return max(0.0, float(total_steps - current_step) / float(max(1, total_steps - warmup_steps)))

    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda)

    # Loss and scaler
    criterion = nn.MSELoss()
    scaler = GradScaler() if device.type == "cuda" else None
    use_amp = device.type == "cuda"

    print(f"\nTraining config:")
    print(f"  Epochs: {NUM_EPOCHS}")
    print(f"  Batch size: {BATCH_SIZE} (effective: {BATCH_SIZE * GRADIENT_ACCUMULATION_STEPS})")
    print(f"  Learning rate: {LEARNING_RATE}")
    print(f"  Max seq length: {MAX_SEQ_LENGTH}")
    print(f"  Gradient accumulation: {GRADIENT_ACCUMULATION_STEPS}")
    print(f"  fp16 mixed precision: {use_amp}")
    print(f"  Total training steps: {total_steps}")
    print()

    best_val_loss = float("inf")

    for epoch in range(NUM_EPOCHS):
        # Training
        model.train()
        total_train_loss = 0.0
        optimizer.zero_grad()

        for step, batch in enumerate(train_loader):
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            target = batch["labels"].to(device)

            if use_amp:
                with autocast():
                    predictions = model(input_ids, attention_mask)
                    loss = criterion(predictions, target) / GRADIENT_ACCUMULATION_STEPS
                scaler.scale(loss).backward()
            else:
                predictions = model(input_ids, attention_mask)
                loss = criterion(predictions, target) / GRADIENT_ACCUMULATION_STEPS
                loss.backward()

            total_train_loss += loss.item() * GRADIENT_ACCUMULATION_STEPS

            if (step + 1) % GRADIENT_ACCUMULATION_STEPS == 0:
                if use_amp:
                    scaler.step(optimizer)
                    scaler.update()
                else:
                    optimizer.step()
                optimizer.zero_grad()
                scheduler.step()

            if (step + 1) % 25 == 0:
                pct = (step + 1) / len(train_loader) * 100
                print(f"  Epoch {epoch + 1}/{NUM_EPOCHS}, Step {step + 1}/{len(train_loader)} ({pct:.0f}%), Loss: {loss.item() * GRADIENT_ACCUMULATION_STEPS:.4f}")

        avg_train_loss = total_train_loss / len(train_loader)

        # Validation
        model.eval()
        total_val_loss = 0.0
        all_preds = []
        all_targets = []

        with torch.no_grad():
            for batch in val_loader:
                input_ids = batch["input_ids"].to(device)
                attention_mask = batch["attention_mask"].to(device)
                target = batch["labels"].to(device)

                if use_amp:
                    with autocast():
                        predictions = model(input_ids, attention_mask)
                        loss = criterion(predictions, target)
                else:
                    predictions = model(input_ids, attention_mask)
                    loss = criterion(predictions, target)

                total_val_loss += loss.item()
                all_preds.append(predictions.cpu().numpy())
                all_targets.append(target.cpu().numpy())

        avg_val_loss = total_val_loss / len(val_loader)

        # Per-criterion RMSE
        all_preds = np.concatenate(all_preds, axis=0)
        all_targets = np.concatenate(all_targets, axis=0)

        print(f"\nEpoch {epoch + 1}/{NUM_EPOCHS}:")
        print(f"  Train Loss: {avg_train_loss:.4f}")
        print(f"  Val Loss:   {avg_val_loss:.4f}")
        for i, crit in enumerate(CRITERIA):
            rmse = float(np.sqrt(np.mean((all_preds[:, i] - all_targets[:, i]) ** 2)))
            print(f"  {crit} RMSE: {rmse:.3f}")
        print()

        # Save best model
        if avg_val_loss < best_val_loss:
            best_val_loss = avg_val_loss
            MODEL_SAVE_PATH.mkdir(parents=True, exist_ok=True)
            torch.save(model.state_dict(), MODEL_SAVE_PATH / "model.pt")
            tokenizer.save_pretrained(MODEL_SAVE_PATH)
            print(f"  [OK] Saved best model (val_loss: {best_val_loss:.4f})")

    print(f"\nTraining complete. Best model saved to {MODEL_SAVE_PATH}", flush=True)
    print(f"Best validation loss: {best_val_loss:.4f}", flush=True)


if __name__ == "__main__":
    train()

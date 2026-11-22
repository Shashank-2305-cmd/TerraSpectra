"""
TerraSpectra AI/ML - Model Training Engine
Member 2: AI/ML Engineer

Unified training pipeline supporting:
- 3D-CNN (Hyperspectral3DCNN)
- Vision Transformer (HyperspectralViT)
- Hybrid 3D-CNN + Vision Transformer (Hybrid3DCNNViT)

Features:
- AdamW optimizer with CosineAnnealingLR scheduling
- Best checkpoint saving based on validation loss and Overall Accuracy (OA)
- Multi-metric logging (Train/Val Loss, Train/Val Accuracy)
- Early stopping
- Exporting model artifacts and configuration metadata
"""

import os
import sys
import json
import time
import argparse
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
from torch.optim import AdamW
from torch.optim.lr_scheduler import CosineAnnealingLR
from torch.utils.data import DataLoader

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml_model.models import get_model
from data_pipeline.datasets.hyperspectral_dataset import HyperspectralDataset


class Trainer:
    """Engine for training, validating, and checkpointing hyperspectral models."""

    def __init__(
        self,
        model_name: str = "hybrid",
        in_bands: int = 30,
        patch_size: int = 11,
        num_classes: int = 16,
        learning_rate: float = 1e-3,
        weight_decay: float = 1e-4,
        device: Optional[str] = None,
        save_dir: str = "artifacts/models"
    ):
        self.model_name = model_name
        self.in_bands = in_bands
        self.patch_size = patch_size
        self.num_classes = num_classes
        self.lr = learning_rate
        self.weight_decay = weight_decay
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)

        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)

        print(f"Initializing {model_name.upper()} model on {self.device}...")
        self.model = get_model(
            model_name=model_name,
            in_bands=in_bands,
            patch_size=patch_size,
            num_classes=num_classes
        ).to(self.device)

        self.criterion = nn.CrossEntropyLoss()
        self.optimizer = AdamW(
            self.model.parameters(),
            lr=self.lr,
            weight_decay=self.weight_decay
        )

        total_params = sum(p.numel() for p in self.model.parameters() if p.requires_grad)
        print(f"Model parameters: {total_params:,}")

    def train_epoch(
        self,
        train_loader: DataLoader,
        max_batches: Optional[int] = None
    ) -> Tuple[float, float]:
        """Train model for a single epoch."""
        self.model.train()
        total_loss = 0.0
        correct = 0
        total_samples = 0

        for batch_idx, (data, targets) in enumerate(train_loader):
            if max_batches and batch_idx >= max_batches:
                break

            data, targets = data.to(self.device), targets.to(self.device)

            self.optimizer.zero_grad()
            outputs = self.model(data)
            loss = self.criterion(outputs, targets)
            loss.backward()

            # Gradient clipping for stability
            torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
            self.optimizer.step()

            total_loss += loss.item() * targets.size(0)
            preds = outputs.argmax(dim=1)
            correct += (preds == targets).sum().item()
            total_samples += targets.size(0)

        epoch_loss = total_loss / max(1, total_samples)
        epoch_acc = (correct / max(1, total_samples)) * 100.0
        return epoch_loss, epoch_acc

    def validate(
        self,
        val_loader: DataLoader,
        max_batches: Optional[int] = None
    ) -> Tuple[float, float]:
        """Evaluate model on validation data."""
        self.model.eval()
        total_loss = 0.0
        correct = 0
        total_samples = 0

        with torch.no_grad():
            for batch_idx, (data, targets) in enumerate(val_loader):
                if max_batches and batch_idx >= max_batches:
                    break

                data, targets = data.to(self.device), targets.to(self.device)
                outputs = self.model(data)
                loss = self.criterion(outputs, targets)

                total_loss += loss.item() * targets.size(0)
                preds = outputs.argmax(dim=1)
                correct += (preds == targets).sum().item()
                total_samples += targets.size(0)

        val_loss = total_loss / max(1, total_samples)
        val_acc = (correct / max(1, total_samples)) * 100.0
        return val_loss, val_acc

    def fit(
        self,
        train_loader: DataLoader,
        val_loader: DataLoader,
        epochs: int = 10,
        max_batches_per_epoch: Optional[int] = None,
        patience: int = 5
    ) -> Dict[str, Any]:
        """Executes full training routine with learning rate scheduling and early stopping."""
        scheduler = CosineAnnealingLR(self.optimizer, T_max=epochs, eta_min=1e-5)
        best_val_loss = float("inf")
        best_val_acc = 0.0
        history = {
            "train_loss": [],
            "train_acc": [],
            "val_loss": [],
            "val_acc": [],
            "epoch_times": []
        }
        no_improve_epochs = 0

        print(f"\nStarting training for {epochs} epochs...")
        print("-" * 65)

        for epoch in range(1, epochs + 1):
            t0 = time.time()
            train_loss, train_acc = self.train_epoch(train_loader, max_batches=max_batches_per_epoch)
            val_loss, val_acc = self.validate(val_loader, max_batches=max_batches_per_epoch)
            scheduler.step()
            epoch_duration = time.time() - t0

            history["train_loss"].append(round(train_loss, 4))
            history["train_acc"].append(round(train_acc, 2))
            history["val_loss"].append(round(val_loss, 4))
            history["val_acc"].append(round(val_acc, 2))
            history["epoch_times"].append(round(epoch_duration, 2))

            print(
                f"Epoch {epoch:02d}/{epochs:02d} | "
                f"Train Loss: {train_loss:.4f} Acc: {train_acc:.2f}% | "
                f"Val Loss: {val_loss:.4f} Acc: {val_acc:.2f}% | "
                f"Time: {epoch_duration:.1f}s"
            )

            # Check for best model
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                best_val_acc = val_acc
                no_improve_epochs = 0
                self.save_checkpoint(
                    filename="best_model.pth",
                    epoch=epoch,
                    val_loss=val_loss,
                    val_acc=val_acc
                )
            else:
                no_improve_epochs += 1

            if no_improve_epochs >= patience:
                print(f"Early stopping triggered after {epoch} epochs.")
                break

        # Save final model checkpoint
        self.save_checkpoint(
            filename=f"{self.model_name}_final.pth",
            epoch=epoch,
            val_loss=val_loss,
            val_acc=val_acc
        )
        self.save_config()

        print("-" * 65)
        print(f"Training completed! Best Val Acc: {best_val_acc:.2f}% (Loss: {best_val_loss:.4f})")
        return history

    def save_checkpoint(
        self,
        filename: str,
        epoch: int,
        val_loss: float,
        val_acc: float
    ) -> Path:
        """Saves PyTorch state dict and training metadata."""
        out_path = self.save_dir / filename
        torch.save(
            {
                "model_name": self.model_name,
                "in_bands": self.in_bands,
                "patch_size": self.patch_size,
                "num_classes": self.num_classes,
                "epoch": epoch,
                "val_loss": val_loss,
                "val_acc": val_acc,
                "state_dict": self.model.state_dict(),
            },
            out_path
        )
        return out_path

    def save_config(self) -> Path:
        """Saves JSON metadata configuration file for deployment."""
        config_path = self.save_dir / "model_config.json"
        config_data = {
            "model_name": self.model_name,
            "in_bands": self.in_bands,
            "patch_size": self.patch_size,
            "num_classes": self.num_classes,
            "framework": f"PyTorch {torch.__version__}",
            "checkpoint": "best_model.pth",
        }
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(config_data, f, indent=4)
        return config_path


def run_training():
    parser = argparse.ArgumentParser(description="Train TerraSpectra Hyperspectral Models")
    parser.add_argument("--model", type=str, default="hybrid", choices=["3dcnn", "vit", "hybrid"])
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch_size", type=int, default=64)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--max_batches", type=int, default=None)
    parser.add_argument("--cube_path", type=str, default="data/processed/pca/pca_30.npy")
    parser.add_argument("--indices_path", type=str, default="data/processed/patches/patch_indices.npz")
    parser.add_argument("--save_dir", type=str, default="artifacts/models")
    args = parser.parse_args()

    train_dataset = HyperspectralDataset(args.cube_path, args.indices_path, split="train")
    val_dataset = HyperspectralDataset(args.cube_path, args.indices_path, split="val")

    train_loader = DataLoader(train_dataset, batch_size=args.batch_size, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=args.batch_size, shuffle=False)

    trainer = Trainer(
        model_name=args.model,
        in_bands=30,
        patch_size=11,
        num_classes=16,
        learning_rate=args.lr,
        save_dir=args.save_dir
    )

    trainer.fit(
        train_loader=train_loader,
        val_loader=val_loader,
        epochs=args.epochs,
        max_batches_per_epoch=args.max_batches
    )


if __name__ == "__main__":
    run_training()

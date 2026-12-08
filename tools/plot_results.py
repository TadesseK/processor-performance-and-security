"""Regenerate the README figure from the recorded accelerator CSVs.

Requires pandas and matplotlib. Run from any working directory.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "GPU_TPU" / "data" / "merged_csv"
OUTPUT = ROOT / "docs" / "figures" / "accelerator-performance.png"
COLORS = {"T4": "#2563eb", "v5e-1": "#0d9488"}
LABELS = {"T4": "NVIDIA T4", "v5e-1": "TPU v5e-1"}


def main():
    cnn = pd.read_csv(DATA / "results_cnn.csv")
    gemma = pd.read_csv(DATA / "results_gemma_epochs.csv")
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.spines.left": False, "axes.spines.bottom": False,
        "axes.titleweight": "bold", "axes.labelcolor": "#334155",
        "text.color": "#0f172a", "xtick.color": "#475569", "ytick.color": "#475569",
        "figure.facecolor": "#ffffff", "axes.facecolor": "#ffffff",
    })
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.7), gridspec_kw={"width_ratios": [1.45, 1]})
    width = 0.34
    configs = [("fp32", 128), ("bf16", 128), ("fp32", 512), ("bf16", 512)]
    x = np.arange(len(configs))
    for offset, device in [(-width / 2, "T4"), (width / 2, "v5e-1")]:
        values = [float(cnn.loc[(cnn.device == device) & (cnn.dtype == dtype) & (cnn.batch == batch), "img_per_s"].iloc[0]) for dtype, batch in configs]
        bars = axes[0].bar(x + offset, values, width=width, color=COLORS[device], label=LABELS[device], zorder=3)
        axes[0].bar_label(bars, labels=[f"{v / 1000:.1f}k" for v in values], padding=4, fontsize=9)
    axes[0].set_xticks(x, [f"{dtype.upper()}\nbatch {batch}" for dtype, batch in configs])
    axes[0].set_ylabel("Training throughput (images/s)")
    axes[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1000:.0f}k"))
    axes[0].set_ylim(0, 128000)
    axes[0].set_title("CIFAR-10 CNN", loc="left", pad=17)
    axes[0].legend(loc="upper left", frameon=False, fontsize=9)
    axes[0].text(0, -0.25, "Median epoch time from epochs 2–5; data already on device.", transform=axes[0].transAxes, fontsize=9, color="#64748b")

    x = np.arange(2)
    for offset, device in [(-width / 2, "T4"), (width / 2, "v5e-1")]:
        values = gemma.loc[gemma.device == device].sort_values("epoch").epoch_s.to_numpy()
        bars = axes[1].bar(x + offset, values, width=width, color=COLORS[device], zorder=3)
        axes[1].bar_label(bars, labels=[f"{v:.2f}" for v in values], padding=4, fontsize=9)
    axes[1].set_xticks(x, ["Epoch 1\nincludes compilation", "Epoch 2"])
    axes[1].set_ylabel("Time (seconds; lower is faster)")
    axes[1].set_ylim(0, 395)
    axes[1].set_title("Gemma 3 1B · rank-4 LoRA", loc="left", pad=17)
    axes[1].text(0, -0.25, "1,000 examples · sequence 256 · batch 2 · float32 policy.", transform=axes[1].transAxes, fontsize=9, color="#64748b")
    for ax in axes:
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#e2e8f0", linewidth=0.8)
        ax.tick_params(length=0, pad=7)
    fig.subplots_adjust(left=0.07, right=0.99, top=0.86, bottom=0.25, wspace=0.3)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(OUTPUT.relative_to(ROOT))


if __name__ == "__main__":
    main()

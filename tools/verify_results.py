"""Recompute the headline report numbers from the original recorded measurements.

Run from the repository root:  python3 tools/verify_results.py
Needs Python 3.8+ and pandas. Reads the four raw Colab ZIPs and the Meltdown/Spectre observations.
"""
import io
import json
import statistics
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "GPU_TPU" / "data" / "raw"
MS = ROOT / "Meltdown_Spectre" / "observations"
RUNS = {
    "T4": ("benchmark_T4_20261124T113932Z_0eb1926.zip", "gemma_T4_20261124T142139Z_a231529.zip"),
    "v5e-1": ("benchmark_v5e-1_20261124T122336Z_c36f810.zip", "gemma_v5e-1_20261126T144229Z_a6c09b7.zip"),
}


def read(zname, member):
    with zipfile.ZipFile(RAW / zname) as z:
        return z.read(member)


def csv(zname, member):
    return pd.read_csv(io.BytesIO(read(zname, member)))


print("== Part 1: matrix multiplication (median of 10 blocked calls) ==")
for dev, (bench, _) in RUNS.items():
    trials = csv(bench, "matmul_trials.csv")
    summary = csv(bench, "matmul.csv")
    med = trials.groupby(["n", "mode"])["time_s"].median().reset_index()
    med["tflops"] = 2 * med["n"] ** 3 / med["time_s"] / 1e12
    for mode, g in med.groupby("mode"):
        best = g.loc[g["tflops"].idxmax()]
        peak = summary[(summary["n"] == best["n"]) & (summary["mode"] == mode)]["peak_ref"].iloc[0]
        pct = f"{100 * best['tflops'] / peak:.1f}%" if peak == peak else "n/a"
        print(f"{dev:6s} {mode:13s} best n={int(best['n']):5d}  {best['tflops']:7.2f} TFLOPS  % of peak {pct}")

print("\n== Part 2: CNN (median of epochs 2-5) ==")
cnn = {}
for dev, (bench, _) in RUNS.items():
    ep = csv(bench, "cnn_epochs.csv")
    acc = csv(bench, "cnn.csv")
    for (dtype, batch), g in ep.groupby(["dtype", "batch"]):
        g = g.sort_values("epoch")
        t = statistics.median(g["epoch_s"].iloc[1:])
        ips = g["images"].iloc[0] / t
        a = acc[(acc["dtype"] == dtype) & (acc["batch"] == batch)]["test_acc"].iloc[0]
        cnn[(dev, dtype, batch)] = ips
        print(f"{dev:6s} {dtype} batch {batch:3d}: epoch {t:.3f} s, {ips:9.0f} images/s, test acc {100 * a:.2f}%")
for dtype in ("fp32", "bf16"):
    for batch in (128, 512):
        r = cnn[("v5e-1", dtype, batch)] / cnn[("T4", dtype, batch)]
        print(f"TPU/T4 throughput ratio, {dtype} batch {batch}: {r:.2f}")

print("\n== Part 3: Gemma ==")
gem, settings = {}, {}
for dev, (_, gz) in RUNS.items():
    gem[dev] = csv(gz, "gemma_epochs.csv")
    settings[dev] = json.loads(read(gz, "settings.json"))
    for _, row in gem[dev].iterrows():
        print(f"{dev:6s} epoch {int(row['epoch'])}: {row['epoch_s']:.2f} s, loss {row['loss']:.4f}, "
              f"peak {row['peak_bytes'] / 2 ** 30:.2f} GiB")
print("Settings identical on both devices:", settings["T4"] == settings["v5e-1"])
print(f"Epoch 2 T4 time / TPU time: {gem['T4']['epoch_s'].iloc[1] / gem['v5e-1']['epoch_s'].iloc[1]:.2f}")

print("\n== Meltdown/Spectre controls ==")
pages = pd.read_csv(MS / "page_access.csv")
print(pd.crosstab(pages["permission"], pages["outcome"]).to_string())
t = pd.read_csv(MS / "dispatch_timings.csv")
wide = t.pivot(index="pair", columns="build", values="elapsed_ns")
ratios = wide["retpoline"] / wide["default"]
q = statistics.quantiles(ratios, n=4, method="inclusive")
print(f"Median paired ratio (retpoline/default, per pair first): {ratios.median():.2f}; "
      f"quartiles {q[0]:.2f} to {q[2]:.2f}; pairs slower {int((ratios > 1).sum())} of {len(ratios)}")

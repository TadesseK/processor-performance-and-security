# GPU and TPU Performance Comparison

[Repository home](../README.md) · [Full report](GPU_TPU_Report.pdf) · [Recorded results](data/merged_csv/)

This study compares **one NVIDIA T4 GPU** with **one Google TPU v5e-1** in Colab. It measures square matrix multiplication, a CIFAR-10 CNN, and Gemma 3 1B LoRA fine-tuning using the same workload settings on each device.

## Experimental design

| Workload | Configuration | Measurement |
| --- | --- | --- |
| Matrix multiplication | Sizes 1,024, 2,048, 4,096, and 8,192; FP32-highest, FP32-default, and BF16 | One cold call, one additional warm-up, and 10 synchronized timed calls per configuration; median TFLOPS |
| CIFAR-10 CNN | Three convolutional layers; FP32/BF16; batch 128/512; Adam at 0.001; five epochs; seed 0 | First-step time, median epoch time from epochs 2–5, images/s, and test accuracy |
| Gemma 3 1B | Rank-4 LoRA; 1,000 context-free Dolly examples; sequence length 256; batch 2; two epochs; seed 6385 | Epoch time, loss, allocator peak memory, and fixed-prompt responses before/after training |

Matrix timing waits for `jax.block_until_ready`, so asynchronous dispatch is included correctly. CNN data is placed on the accelerator before training; its throughput excludes initial transfer, disk loading, and evaluation. Gemma epoch 1 includes compilation, while epoch 2 provides the warm comparison. Both devices use a float32 Keras policy, which leaves backend-specific matmul precision choices in place.

## Run in Colab

| Notebook | Open | Purpose |
| --- | --- | --- |
| [01_Matrix_and_CNN.ipynb](notebooks/01_Matrix_and_CNN.ipynb) | [Open in Colab](https://colab.research.google.com/github/TadesseK/processor-performance-and-security/blob/main/GPU_TPU/notebooks/01_Matrix_and_CNN.ipynb) | Matrix, precision, and CNN sweeps |
| [02_Gemma_LoRA.ipynb](notebooks/02_Gemma_LoRA.ipynb) | [Open in Colab](https://colab.research.google.com/github/TadesseK/processor-performance-and-security/blob/main/GPU_TPU/notebooks/02_Gemma_LoRA.ipynb) | Model download, LoRA training, and response comparison |
| [03_Merge_Results.ipynb](notebooks/03_Merge_Results.ipynb) | [Open in Colab](https://colab.research.google.com/github/TadesseK/processor-performance-and-security/blob/main/GPU_TPU/notebooks/03_Merge_Results.ipynb) | Validate four result archives and export merged CSVs and plots |

1. Open notebook 01. Select **Runtime → Change runtime type → T4 GPU**, save, connect, and run all cells. Download the exported ZIP. Repeat with **v5e-1 TPU**.
2. Accept the Gemma model license on Kaggle. Add a Kaggle API token to Colab Secrets as `KAGGLE_API_TOKEN` and grant notebook access. The notebook also supports the `KAGGLE_USERNAME` / `KAGGLE_KEY` pair from the same account.
3. Run notebook 02 in a **fresh T4 runtime**, download its ZIP, and repeat in a fresh v5e-1 runtime with identical settings.
4. Run notebook 03 in a CPU runtime and upload all four ZIPs. Download the merged results and comparison charts.

Keep the preinstalled JAX accelerator runtime. The setup checks dependencies and repairs the Flax NNX import while constraining JAX to its installed version. Model weights and datasets are downloaded at runtime and are not bundled in this repository.

## Recorded data

| File or folder | Contents |
| --- | --- |
| [data/raw/](data/raw/) | Four original benchmark/Gemma archives, including settings and environment records |
| [run_records.json](data/run_records.json) | Device and stage mapping, run identifiers, archive hashes, and recorded setup issues |
| [results_matmul.csv](data/merged_csv/results_matmul.csv) | Matrix throughput, cold/warm timings, and peak references |
| [results_matmul_trials.csv](data/merged_csv/results_matmul_trials.csv) | Individual timed matrix calls |
| [results_precision.csv](data/merged_csv/results_precision.csv) | Error against a host float64 reference at size 1,024 |
| [results_cnn.csv](data/merged_csv/results_cnn.csv) | CNN timing, throughput, accuracy, and unrecorded cost fields |
| [results_cnn_epochs.csv](data/merged_csv/results_cnn_epochs.csv) | Per-epoch CNN measurements |
| [results_gemma_epochs.csv](data/merged_csv/results_gemma_epochs.csv) | Gemma epoch times, losses, and peak allocator bytes |
| [results_gemma_outputs.csv](data/merged_csv/results_gemma_outputs.csv) | Fixed-prompt responses before and after fine-tuning |
| [environments.csv](data/merged_csv/environments.csv) | Software versions and device details for each primary run |

The report's tables and plots use these primary archives. Console screenshots in the report document later repeat runs with different timings; [screenshot_runs.md](evidence/screenshot_runs.md) maps their identifiers and available environment details.

## Findings and limits

The TPU reached **178.55 TFLOPS** for BF16 matrix multiplication. For the CNN, it led at batch 512 by **2.39× in FP32** and **2.60× in BF16**, while T4 led at batch 128. Gemma epoch 2 took **314.61 s on T4** and **11.03 s on TPU**. Final losses were similar, but both tuned responses became one sentence despite two-sentence requests.

These results describe the recorded device pair and workload settings. Training used one primary run and seed per configuration; profiler, power, and clock measurements were not collected. The shared Keras policy does not establish identical low-level arithmetic on GPU and TPU.

The sessions incurred no direct charge, and CU/hour rates were not recorded. CU/epoch therefore remains unavailable. Colab Enterprise pricing and third-party rates cannot supply the missing session measurements. The report instead gives the formula and conditional break-even rate ratios.

## Verification and troubleshooting

From the repository root:

```bash
python3 -m pip install -r tools/requirements.txt
python3 tools/verify_results.py
```

The verifier reads the original archives and recomputes the matrix, CNN, Gemma, and security-control headline values.

- **Flax NNX import error:** rerun the notebook's dependency-check cell, which constrains the installed JAX version.
- **Gemma download returns HTTP 403:** check the Kaggle account's license acceptance and the notebook's access to Colab Secrets.
- **TPU allocation or usage-limit message:** a TPU must be allocated before continuing; the recorded attempt is preserved in [TPU_allocation_attempt.json](data/TPU_allocation_attempt.json).
- **Training run is interrupted:** restart in a fresh session and retain the settings and output ZIP from the completed run.

The [report](GPU_TPU_Report.pdf) includes numerical-error analysis, cost break-even calculations, qualitative model outputs, and the comparison with Wang et al. (2019).

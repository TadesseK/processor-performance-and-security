# Processor Performance and Security

Two experimental studies of modern processors: **GPU–TPU performance** across matrix multiplication, CNN training, and language-model fine-tuning; and **Spectre–Meltdown behavior** alongside page-permission and retpoline controls.

The repository brings together the final reports, runnable notebooks, control programs, recorded measurements, and terminal evidence.

## Explore the experiments

| Study | What it investigates | Report | Code and reproduction |
| --- | --- | --- | --- |
| **GPU vs TPU** | How workload, batch size, and precision affect an NVIDIA T4 and Google TPU v5e-1 | [Read the PDF](GPU_TPU/GPU_TPU_Report.pdf) | [Experiment guide](GPU_TPU/README.md) · [Notebooks](GPU_TPU/notebooks/) |
| **Spectre and Meltdown** | Process-local disclosure, hardware susceptibility, page permissions, and indirect-branch mitigation overhead | [Read the PDF](Meltdown_Spectre/Meltdown_Spectre_Report.pdf) | [Experiment guide](Meltdown_Spectre/README.md) · [Control programs](Meltdown_Spectre/src/) |

## Measured results

![Measured CIFAR-10 throughput and Gemma LoRA epoch times on T4 and TPU v5e-1](docs/figures/accelerator-performance.png)

CNN throughput uses the median epoch time from epochs 2–5. Gemma timings show each epoch separately; epoch 1 includes compilation. Sources: [CNN results](GPU_TPU/data/merged_csv/results_cnn.csv) and [Gemma results](GPU_TPU/data/merged_csv/results_gemma_epochs.csv).

| Experiment | Recorded finding | Interpretation |
| --- | --- | --- |
| Matrix multiplication | TPU BF16 reached **178.55 TFLOPS** at size 8,192 | Precision and matrix size strongly affected throughput; FP32-highest is reported separately. |
| CIFAR-10 CNN | At batch 512, TPU throughput was **2.39×** T4 in FP32 and **2.60×** in BF16 | At batch 128, T4 led in both modes. The accelerator ranking depended on batch size. |
| Gemma 3 1B LoRA | Epoch 2 took **314.61 s** on T4 and **11.03 s** on TPU: a **28.53×** time ratio | The shared float32 Keras policy retained backend-specific precision paths. |
| Spectre variant 1 | Screenshots show recognizable process-local secret text | The saved portions establish disclosure, without establishing complete 100-byte accuracy. |
| Meltdown | No reliable recovery during the timed attempts; the AMD laptop reported **“Not affected”** | The result is consistent with the processor's documented behavior for the original Meltdown variant. |
| Retpoline control | Median paired slowdown: **3.87×** on the AMD guest; **6.33×** in the Colab repeat | These are indirect-call microbenchmark results; application overhead depends on the workload. |

The reports discuss the measurement boundaries and limitations. Training used one primary run and seed per configuration. Colab compute-unit rates were not recorded, so measured CU costs are unavailable.

## Reproduce

### Check the recorded numbers locally

```bash
git clone https://github.com/TadesseK/processor-performance-and-security.git
cd processor-performance-and-security
python3 -m pip install -r tools/requirements.txt
python3 tools/verify_results.py
```

The verifier recomputes headline values from the four original Colab archives and the saved security-control CSVs. It does not require a GPU or TPU.

### Run the accelerator notebooks

| Step | Notebook | Runtime |
| --- | --- | --- |
| 1 | [Matrix multiplication and CNN](https://colab.research.google.com/github/TadesseK/processor-performance-and-security/blob/main/GPU_TPU/notebooks/01_Matrix_and_CNN.ipynb) | Run once on T4 and once on v5e-1 |
| 2 | [Gemma LoRA](https://colab.research.google.com/github/TadesseK/processor-performance-and-security/blob/main/GPU_TPU/notebooks/02_Gemma_LoRA.ipynb) | Use a fresh session on each accelerator |
| 3 | [Merge and plot results](https://colab.research.google.com/github/TadesseK/processor-performance-and-security/blob/main/GPU_TPU/notebooks/03_Merge_Results.ipynb) | CPU; upload the four exported ZIPs |

Keep Colab's preinstalled accelerator JAX runtime. Gemma requires model-license acceptance and Kaggle credentials in Colab Secrets. See the [GPU–TPU guide](GPU_TPU/README.md) for settings and troubleshooting.

### Run the Linux controls

On x86-64 Linux with Python 3.10+, GCC, binutils, and util-linux:

```bash
python3 Meltdown_Spectre/run_experiment.py --out runs/security
```

Choose a fresh output directory. The driver compiles both C controls, records the environment, checks page outcomes and arithmetic checksums, and saves 12 paired default/retpoline timings. The [security guide](Meltdown_Spectre/README.md) explains the separate upstream attack demonstrations.

## Repository guide

| Location | Contents |
| --- | --- |
| [GPU_TPU/](GPU_TPU/) | Accelerator report, three notebooks, and experiment guide |
| [GPU_TPU/data/raw/](GPU_TPU/data/raw/) | Four original measurement archives |
| [GPU_TPU/data/merged_csv/](GPU_TPU/data/merged_csv/) | Eight CSVs covering timings, accuracy, numerical error, generations, and environments |
| [Meltdown_Spectre/](Meltdown_Spectre/) | Security report, experiment driver, and C controls |
| [Meltdown_Spectre/observations/](Meltdown_Spectre/observations/) | Original control measurements, environment, and compiler evidence |
| [Meltdown_Spectre/evidence/](Meltdown_Spectre/evidence/) | Laptop demonstration and Colab control screenshots |
| [tools/](tools/) | Numerical verification and README chart generation |

To regenerate the overview chart, install `matplotlib` alongside the verifier dependencies, then run `python3 tools/plot_results.py`.

## Sources and attribution

The security demonstrations use [flxwu/spectre-attack-demo](https://github.com/flxwu/spectre-attack-demo) and [IAIK/meltdown](https://github.com/isec-tugraz/meltdown). Those upstream projects retain their own licensing terms; their attack source code is linked rather than copied here.

The accelerator work uses JAX/Flax, Keras/KerasHub, CIFAR-10, Gemma 3 1B, and a pinned revision of Databricks Dolly. Model weights and datasets are downloaded by the notebooks. Full references and methodological discussion appear in the two reports.

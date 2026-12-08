# Spectre and Meltdown Experiments

[Repository home](../README.md) · [Full report](Meltdown_Spectre_Report.pdf) · [Terminal evidence](evidence/)

This study documents Spectre variant 1 and Meltdown demonstration runs on an AMD Ryzen laptop, then measures ordinary page-permission enforcement and the overhead of retpoline in separate Linux guests. The report explains each mechanism and places the screenshots beside the relevant procedure and interpretation.

## Environments

| Use | Processor | Operating system / kernel | Compiler |
| --- | --- | --- | --- |
| Attack demonstrations | AMD Ryzen 5 7530U | Ubuntu 24.04.3 LTS under WSL2; 6.6.87.2-microsoft-standard-WSL2 | GCC 13.3.0 |
| Original supporting controls | AMD EPYC 9V74 | Debian 13; Linux 6.18.57 | GCC 14.2.0 |
| Repeat supporting controls | Intel Xeon, 2.20 GHz | Colab VM; Linux 6.6.159+ | GCC 13.3.0 |

[CPU and vulnerability status](evidence/laptop_cpu_status.png) and [Ubuntu/compiler details](evidence/laptop_environment.png) document the laptop setup. The original control guest did not expose the vulnerability-status files; its saved [environment record](observations/environment.json) preserves those errors. Guest-visible status does not establish every mitigation on a physical host.

## Demonstrations and observations

### Spectre variant 1

The [upstream demonstration](https://github.com/flxwu/spectre-attack-demo) was compiled with `gcc -O0 *.c -o spectre` and run using `taskset -c 0 ./spectre`. It requests a 100-byte read through a bounds-check-bypass gadget targeting data inside its own process.

The [build and initial output](evidence/spectre_build_and_output.png) show decoded characters beginning “This is some sample”. The [later output](evidence/spectre_secret_output.png) includes zero bytes and another recognizable “This is” sequence. These saved portions support disclosure of process-local secret text. They do not establish a complete 100-byte accuracy rate. The program's score counts cache-hit observations, rather than giving a probability that a byte is correct.

### Meltdown

The [IAIK/meltdown demonstration](https://github.com/isec-tugraz/meltdown) was built with its supplied Makefile. Its `test`, `kaslr`, and `reliability` programs were pinned to one logical CPU and stopped after 10 seconds each.

| Program | Recorded outcome |
| --- | --- |
| `test` | Printed a different sequence from the expected accessible test string; no reliable recovery |
| `kaslr` | No validated direct physical-map offset returned before timeout |
| `reliability` | Reported 0.41% success over 109,014 scored values |

The [terminal evidence](evidence/meltdown_output.png) shows the outputs and timeouts. The laptop reported Meltdown as **“Not affected”**, consistent with AMD's documented non-susceptibility to the original CVE-2017-5754 variant. The reliability demo also lacked a validated direct-map offset. Its low score therefore does not establish a successful privileged-data leak, and its counter is not a count of every low-level read attempt.

## Repeat the supporting controls

Requirements: **x86-64 Linux, Python 3.10+, GCC, binutils (`nm`), and util-linux (`lscpu`)**. From the repository root:

```bash
python3 Meltdown_Spectre/run_experiment.py --out runs/security
```

Choose a fresh output directory; the driver refuses to overwrite existing observations. It compiles the two C programs in a temporary directory, pins to one available logical CPU when supported, records the environment and source hashes, and writes CSV/JSON results.

| Program | Procedure | What it measures |
| --- | --- | --- |
| [page_control.c](src/page_control.c) | Read the public byte 7 from `PROT_READ` and `PROT_NONE` pages in child processes; 10 trials each | Ordinary architectural page-permission enforcement |
| [public_dispatch.c](src/public_dispatch.c) | Make 5,000,000 indirect calls per sample; compare default and retpoline builds over 12 paired trials | The cost of a Spectre variant-2 defense in an indirect-call-heavy loop |

The default build uses `-O2`. The current retpoline build uses `-O2 -mindirect-branch=thunk -fcf-protection=none`; the last flag resolves a compiler-option conflict observed in the repeat environment. The original saved run used `-O2 -mindirect-branch=thunk`, and that environment record remains unchanged.

The driver warms each binary once, balances which build runs first across six pairs each, and shuffles the order with seed 6385. It checks arithmetic checksums and records the retpoline thunk symbols. The page control contains no transient disclosure gadget; retpoline addresses variant 2, while the Spectre demonstration above exercises variant 1.

## Recorded control results

| Measurement | Original AMD guest | Colab repeat |
| --- | --- | --- |
| Readable page | 10/10 reads returned byte 7 | 10/10 reads returned byte 7 |
| No-access page | 10/10 SIGSEGV faults | 10/10 SIGSEGV faults |
| Default median, ns/call | 1.82 | 5.71 |
| Retpoline median, ns/call | 7.01 | 42.02 |
| Median paired retpoline/default ratio | **3.87×** | **6.33×** |
| Interquartile range of paired ratios | 3.82–3.91 | 5.65–8.74 |
| Pairs slower with retpoline | 12/12 | 12/12 |

Original measurements are in [dispatch_timings.csv](observations/dispatch_timings.csv), [page_access.csv](observations/page_access.csv), and [summary.json](observations/summary.json), with [compiler evidence](observations/compiler_evidence.json). The Colab repeat is preserved in the [page-control](evidence/colab_page_control.png) and [dispatch-summary](evidence/colab_dispatch_summary.png) screenshots.

Paired ratios are calculated for each trial before taking their median. They need not equal the ratio of the two separately calculated median times. These microbenchmark slowdowns depend on hardware and compiler configuration and should not be applied to whole applications.

To recalculate the original results alongside the accelerator measurements, run `python3 tools/verify_results.py` from the repository root after installing `tools/requirements.txt`.

## Sources

The report cites the upstream demonstrations, Linux documentation on Spectre and page-table isolation, GCC's indirect-branch options, `mprotect(2)`, and the relevant AMD/Intel guidance. Upstream attack source is linked above; the two supporting controls and experiment driver are included here.

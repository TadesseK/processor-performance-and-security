# Screenshot runs

The report's tables and plots use the complete archives in `data/raw/`. Run IDs
and SHA-256 digests for those archives are in `data/run_records.json`.
The output screenshots show separate repeat runs. Their full raw archives are
not included in this package, so their displayed timings are supplementary.

| Report figures | Run ID | Available software record |
| --- | --- | --- |
| 3 and 6 | benchmark_T4_20261208T034255Z_c94bba2 | T4 repeat. Complete environment record was not saved in this package. |
| 4 and 7 | benchmark_v5e-1_20261204T181104Z_6890e71 | JAX/jaxlib 0.11.2, Flax 0.12.12, Optax 0.2.9, Keras 3.13.2, Python 3.13.18, libtpu 0.0.50. Runtime release-colab-external-images_20261203-060057_RC00. |
| 9 | gemma_v5e-1_20261208T030311Z_bd82d97 | JAX/jaxlib 0.11.2, Flax 0.11.2, Optax 0.2.9, Keras 3.15.1, KerasHub 0.26.0, Python 3.13.18. Runtime release-colab-external-images_20261204-060048_RC00. |
| 10 | gemma_T4_20261205T211015Z_4102d71 | JAX/jaxlib 0.11.1, Flax 0.11.2, Optax 0.2.9, Keras 3.13.2, KerasHub 0.26.0, Python 3.13.16. Runtime release-colab-external-images_20261203-060057_RC00. |

All timestamps embedded in run IDs are UTC. The screenshots are retained as
captured, and their output has not been substituted with primary-run numbers.

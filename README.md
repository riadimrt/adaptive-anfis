# Adaptive GA-ANFIS for Temporal-Drift-Aware Multi-Criteria Ranking

Reproducibility package for two companion studies:

1. **Adaptive Neuro-Fuzzy Ranking Under Temporal Drift: A Controlled Benchmark with Genetic-Algorithm Ablation** (companion article 1)
2. **Interpretability and Accuracy Trade-offs in Adaptive Multi-Criteria Ranking Under Drift** (companion article 2)

## Overview

This repository benchmarks six multi-criteria ranking models — Simple Additive
Weighting (SAW), Weighted Product (WP), standard ANFIS, Adaptive ANFIS, static
GA-ANFIS, and Adaptive GA-ANFIS — across four synthetic drift scenarios
(stationary, gradual drift, sudden shift, and nonlinear noise), a targeted
sudden-shift recovery experiment, and a genetic-algorithm/rule-count ablation
study. All data in this repository are synthetic, generated for controlled
evaluation; no real-world social-assistance or other personal records are
included.

## Repository structure

```
.
├── src/                    # Core implementation (models, experiments, metrics)
├── configs/                # Experiment configuration files
├── scripts/                # Analysis and figure-generation scripts
├── results/
│   ├── research_run/       # Main benchmark (12 periods, 4 scenarios)
│   ├── sudden_shift_targeted/   # Targeted recovery experiment (20 periods, shift at t=10)
│   └── ablation/           # Rule-count / genetic-algorithm ablation
├── tests/                  # Unit tests
├── app.py                  # GUI entry point
├── requirements.txt
└── run_*.bat               # Windows launch scripts for each experiment
```

## Requirements

See `requirements.txt`. Developed and run with Python 3 on Windows.

## Reproducing the companion articles' results

| Object | Source |
|---|---|
| Article 1, Table 3 / Fig. 3 | `results/research_run/aggregate.csv`, `trace.csv` |
| Article 1, Table 4 | `results/research_run/comparisons.csv` |
| Article 1, Table 5 / Fig. 4 | `results/sudden_shift_targeted/recovery_summary.csv`, `trace.csv` |
| Article 1, Table 6 | `results/ablation/ablation_aggregate.csv`, `ablation_effect_sizes.csv` |
| Article 2, Tables 3–4 / Fig. 3 | `results/ablation/ablation_aggregate.csv`, `ablation_effect_sizes.csv` |

## Citation

See [`CITATION.cff`](./CITATION.cff).

## License

[ISI: pilih lisensi, mis. MIT untuk kode, CC-BY-4.0 untuk data]

## Contact

Ferry Susanto — ferrysusanto80@gmail.com
Riadi Marta Dinata — riadimrt@gmail.com

# Article analysis outputs

Effect sizes use replicate-level means as the inferential unit. Negative Cohen's d is favorable for NRMSE; positive Cohen's d is favorable for ranking metrics.

comparisons_with_holm.csv applies Holm correction within each scenario and metric family. Use adjusted p-values for claims involving multiple baselines.

Recovery is defined only for models that are demonstrably disrupted at the shift, followed by two consecutive post-shift periods with mean NRMSE no more than 10% above the pre-shift mean. Models that were not disrupted are marked not_disrupted, not recovery_time=0.

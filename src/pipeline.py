"""Canonical reproducible profiles for the final study."""
from __future__ import annotations
import argparse, json
from .config import ExperimentConfig
from .experiments import run_experiment

def build_config(profile):
    if profile == "main":
        return ExperimentConfig(
            n_entities=300, n_periods=12, n_criteria=5,
            warmup_periods=3, window_periods=5,
            population_size=24, generations=30,
            crossover_rate=0.8, mutation_rate=0.12,
            repetitions=10,
            scenarios=["stationary","gradual_drift","sudden_shift","nonlinear_noise"],
            top_k=20, seed=20260919)
    if profile == "sudden_targeted":
        return ExperimentConfig(
            n_entities=300, n_periods=20, n_criteria=5,
            warmup_periods=3, window_periods=5,
            population_size=24, generations=30,
            crossover_rate=0.8, mutation_rate=0.12,
            repetitions=10, scenarios=["sudden_shift"], top_k=20, seed=20260919)
    raise ValueError(profile)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--profile',choices=['main','sudden_targeted'],required=True)
    p.add_argument('--out',required=True)
    a=p.parse_args(); cfg=build_config(a.profile)
    result=run_experiment(cfg, output_dir=a.out, progress=lambda pct,msg: print(f'{pct:.1%} {msg}', flush=True))
    print(json.dumps({'profile':a.profile,'out':a.out,'config':cfg.to_dict(),
                      'metrics_rows':len(result['metrics']),'aggregate_rows':len(result['aggregate']),
                      'comparison_rows':len(result['comparisons'])},indent=2))

if __name__=='__main__': main()

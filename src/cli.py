import argparse, json
from .config import ExperimentConfig
from .experiments import run_experiment

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--preset", choices=["demo","research"], default="demo")
    p.add_argument("--out", default="results/latest")
    args = p.parse_args()
    if args.preset == "research":
        cfg = ExperimentConfig(n_entities=500, n_periods=20, repetitions=10, population_size=40, generations=80)
    else:
        cfg = ExperimentConfig(n_entities=180, n_periods=10, repetitions=2, population_size=16, generations=15,
                               scenarios=["stationary","gradual_drift","sudden_shift","nonlinear_noise"])
    result = run_experiment(cfg, output_dir=args.out, progress=lambda p,m: print(f"{p:.0%} {m}"))
    print(json.dumps({"aggregate_rows": len(result["aggregate"]), "comparison_rows": len(result["comparisons"]), "out": args.out}, indent=2))

if __name__ == "__main__": main()

from __future__ import annotations
import json, os, time
import numpy as np
import pandas as pd
from .config import ExperimentConfig
from .data import generate_synthetic
from .metrics import metric_dict, rank_stability
from .models import SAWModel, WPModel, StandardANFIS, GAANFIS

def _fit_predict(model, Xtr, ytr, Xte, top_k):
    t0 = time.perf_counter()
    model.fit(Xtr, ytr)
    pred = model.predict(Xte)
    return pred, time.perf_counter() - t0

def _aggregate(rows):
    df = pd.DataFrame(rows)
    keys = ["scenario", "model", "metric"]
    out = df.groupby(keys, as_index=False)["value"].agg(["mean", "std", "count"]).reset_index()
    out["ci95"] = 1.96 * out["std"].fillna(0) / np.sqrt(out["count"].clip(lower=1))
    return out

def _paired_permutation(a, b, seed=7, n_perm=1000):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = a-b
    observed = float(np.mean(d))
    if len(d) == 0: return {"mean_difference": None, "p_value": None}
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(n_perm):
        signs = rng.choice([-1,1], size=len(d))
        if abs(np.mean(d*signs)) >= abs(observed): hits += 1
    return {"mean_difference": observed, "p_value": float((hits+1)/(n_perm+1))}

def run_experiment(config=None, progress=None, output_dir=None):
    cfg = config if isinstance(config, ExperimentConfig) else ExperimentConfig(**(config or {}))
    os.makedirs(output_dir or "results", exist_ok=True)
    metric_rows = []
    trace_rows = []
    comparison_rows = []
    total = len(cfg.scenarios) * cfg.repetitions
    done = 0
    for sidx, scenario in enumerate(cfg.scenarios):
        for rep in range(cfg.repetitions):
            seed = cfg.seed + sidx*1000 + rep
            df = generate_synthetic(cfg.n_entities, cfg.n_periods, cfg.n_criteria, scenario, seed)
            if output_dir:
                dataset_dir = os.path.join(output_dir, "datasets")
                os.makedirs(dataset_dir, exist_ok=True)
                df.to_csv(os.path.join(dataset_dir, f"synthetic_{scenario}_seed_{seed}.csv"), index=False)
            feature_cols = ["c1","c2","c3","c4","c5"]
            initial = df[df.time < cfg.warmup_periods]
            X0, y0 = initial[feature_cols].to_numpy(), initial.target_score.to_numpy()
            static_models = {
                "SAW": SAWModel(),
                "WP": WPModel(),
                "ANFIS-standard": StandardANFIS(ridge_lambda=cfg.ridge_lambda),
                "GA-ANFIS-static": GAANFIS(population_size=cfg.population_size, generations=cfg.generations,
                    crossover_rate=cfg.crossover_rate, mutation_rate=cfg.mutation_rate,
                    ridge_lambda=cfg.ridge_lambda, seed=seed),
            }
            for model in static_models.values(): model.fit(X0, y0)
            previous_preds = {}
            for t in range(cfg.warmup_periods, cfg.n_periods):
                test = df[df.time == t]
                Xte, yte = test[feature_cols].to_numpy(), test.target_score.to_numpy()
                train = df[df.time < t]
                train = train[train.time >= max(0, t-cfg.window_periods)]
                Xtr, ytr = train[feature_cols].to_numpy(), train.target_score.to_numpy()
                predictions = {}
                fit_times = {}
                for name, model in static_models.items():
                    t0 = time.perf_counter(); predictions[name] = model.predict(Xte); fit_times[name] = time.perf_counter()-t0
                adaptive_anfis = StandardANFIS(ridge_lambda=cfg.ridge_lambda)
                predictions["Adaptive ANFIS"], fit_times["Adaptive ANFIS"] = _fit_predict(adaptive_anfis, Xtr, ytr, Xte, cfg.top_k)
                adaptive = GAANFIS(population_size=cfg.population_size, generations=cfg.generations,
                    crossover_rate=cfg.crossover_rate, mutation_rate=cfg.mutation_rate,
                    ridge_lambda=cfg.ridge_lambda, seed=seed+t)
                predictions["Adaptive GA-ANFIS"], fit_times["Adaptive GA-ANFIS"] = _fit_predict(adaptive, Xtr, ytr, Xte, cfg.top_k)
                for name, pred in predictions.items():
                    md = metric_dict(yte, pred, cfg.top_k)
                    md["rank_stability"] = rank_stability(previous_preds[name], pred) if name in previous_preds else np.nan
                    md["adaptation_gain"] = np.nan
                    md["inference_seconds"] = fit_times[name]
                    for metric, value in md.items():
                        if np.isfinite(value):
                            metric_rows.append({"scenario":scenario,"rep":rep,"seed":seed,"time":t,"model":name,"metric":metric,"value":float(value)})
                    previous_preds[name] = pred
                    trace_rows.append({"scenario":scenario,"rep":rep,"seed":seed,"time":t,"model":name,
                                       "rmse":md["rmse"],"nrmse":md["nrmse"],"ndcg_at_k":md["ndcg_at_k"],
                                       "spearman":md["spearman"],"rank_stability":md["rank_stability"]})
            done += 1
            if progress: progress(done/total, f"{scenario} repetition {rep+1}/{cfg.repetitions}")
    metrics_df = pd.DataFrame(metric_rows)
    trace_df = pd.DataFrame(trace_rows)
    # Statistical unit = replicate-level mean, not each time point. This avoids
    # treating repeated periods from one seed as independent observations.
    comparison_rows = []
    for scenario in cfg.scenarios:
        sub = metrics_df[metrics_df.scenario == scenario]
        for metric in ["nrmse", "ndcg_at_k"]:
            p = sub[sub.metric == metric].pivot_table(index=["rep", "time"], columns="model", values="value", aggfunc="mean")
            if "Adaptive GA-ANFIS" not in p.columns:
                continue
            rep_mean = p.groupby(level="rep").mean(numeric_only=True)
            for baseline in [c for c in rep_mean.columns if c != "Adaptive GA-ANFIS"]:
                pair = rep_mean[["Adaptive GA-ANFIS", baseline]].dropna()
                if len(pair) == 0:
                    continue
                result = _paired_permutation(pair["Adaptive GA-ANFIS"].values, pair[baseline].values, seed=cfg.seed, n_perm=2000)
                d = pair["Adaptive GA-ANFIS"].values - pair[baseline].values
                comparison_rows.append({
                    "scenario": scenario, "metric": metric, "baseline": baseline,
                    "n_reps": int(len(d)), "mean_difference": float(np.mean(d)),
                    "std_difference": float(np.std(d, ddof=1)) if len(d) > 1 else 0.0,
                    "ci95": float(1.96*np.std(d, ddof=1)/np.sqrt(len(d))) if len(d) > 1 else 0.0,
                    "p_value": result["p_value"]
                })
    agg_df = _aggregate(metric_rows)
    comp_df = pd.DataFrame(comparison_rows)
    result = {"config": cfg.to_dict(), "metrics": metrics_df, "trace": trace_df, "aggregate": agg_df, "comparisons": comp_df}
    if output_dir:
        metrics_df.to_csv(os.path.join(output_dir, "metrics_long.csv"), index=False)
        trace_df.to_csv(os.path.join(output_dir, "trace.csv"), index=False)
        agg_df.to_csv(os.path.join(output_dir, "aggregate.csv"), index=False)
        comp_df.to_csv(os.path.join(output_dir, "comparisons.csv"), index=False)
        with open(os.path.join(output_dir, "config.json"), "w") as f: json.dump(cfg.to_dict(), f, indent=2)
    return result

def demo_json(result):
    agg = result["aggregate"]
    if agg.empty: return {"config": result["config"], "rows": [], "comparisons": []}
    view = agg[agg.metric.isin(["nrmse","ndcg_at_k","spearman","mae","kendall","precision_at_k"])].copy()
    rows = view.to_dict(orient="records")
    comps = result["comparisons"].head(40).to_dict(orient="records")
    return {"config": result["config"], "rows": rows, "comparisons": comps}

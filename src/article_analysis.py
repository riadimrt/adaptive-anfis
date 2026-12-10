"""Article-facing analysis: effect sizes, temporal figures, and recovery summaries.

This module deliberately separates statistical significance from practical effect.
It uses replicate-level means as the inferential unit for synthetic experiments.
"""
from __future__ import annotations
import argparse, json, os
import numpy as np
import pandas as pd


def cohens_d_paired(adaptive, baseline):
    d = np.asarray(adaptive, dtype=float) - np.asarray(baseline, dtype=float)
    d = d[np.isfinite(d)]
    if len(d) < 2:
        return {"n_reps": int(len(d)), "mean_difference": float(np.mean(d)) if len(d) else np.nan,
                "sd_difference": np.nan, "cohens_d": np.nan}
    sd = float(np.std(d, ddof=1))
    return {"n_reps": int(len(d)), "mean_difference": float(np.mean(d)),
            "sd_difference": sd, "cohens_d": float(np.mean(d)/sd) if sd > 0 else 0.0}


def compute_effect_sizes(metrics_path, out_path, adaptive_name="Adaptive GA-ANFIS"):
    df = pd.read_csv(metrics_path)
    needed = {"scenario", "rep", "time", "model", "metric", "value"}
    missing = needed - set(df.columns)
    if missing:
        raise ValueError(f"metrics_long.csv missing columns: {sorted(missing)}")
    metrics = ["nrmse", "ndcg_at_k", "spearman", "kendall"]
    baselines = [x for x in df.model.unique() if x != adaptive_name]
    rows = []
    for scenario in sorted(df.scenario.unique()):
        for metric in metrics:
            sub = df[(df.scenario == scenario) & (df.metric == metric)]
            if sub.empty or adaptive_name not in sub.model.unique():
                continue
            p = sub.pivot_table(index=["rep", "time"], columns="model", values="value", aggfunc="mean")
            rep_mean = p.groupby(level="rep").mean(numeric_only=True)
            for baseline in baselines:
                if baseline not in rep_mean.columns:
                    continue
                pair = rep_mean[[adaptive_name, baseline]].dropna()
                stats = cohens_d_paired(pair[adaptive_name], pair[baseline])
                rows.append({"scenario":scenario,"metric":metric,"adaptive":adaptive_name,
                             "baseline":baseline,**stats})
    out = pd.DataFrame(rows)
    out.to_csv(out_path, index=False)
    return out


def _trace_summary(trace):
    group = trace.groupby(["scenario","model","time"], as_index=False)
    out = group.agg(mean=("nrmse","mean"), std=("nrmse","std"), count=("nrmse","count"))
    out["ci95"] = 1.96 * out["std"].fillna(0) / np.sqrt(out["count"].clip(lower=1))
    return out


def _plot_metric(trace, metric, out_path, scenarios, title, lower_is_better=False):
    import matplotlib.pyplot as plt
    colors = {"SAW":"#8c8c8c", "WP":"#b5651d", "ANFIS-standard":"#3366cc",
              "Adaptive ANFIS":"#2a9d8f", "GA-ANFIS-static":"#9467bd", "Adaptive GA-ANFIS":"#d62728"}
    fig, axes = plt.subplots(1, len(scenarios), figsize=(6.8*len(scenarios), 4.8), squeeze=False)
    for ax, scenario in zip(axes[0], scenarios):
        sub = trace[(trace.scenario == scenario)].copy()
        if sub.empty: continue
        g = sub.groupby(["model","time"], as_index=False)[metric].agg(["mean","std","count"]).reset_index()
        for model in sorted(g.model.unique()):
            z = g[g.model == model].sort_values("time")
            if z.empty: continue
            ci = 1.96*z["std"].fillna(0)/np.sqrt(z["count"].clip(lower=1))
            color = colors.get(model, None)
            ax.plot(z.time, z["mean"], marker="o", linewidth=2, label=model, color=color)
            ax.fill_between(z.time, z["mean"]-ci, z["mean"]+ci, alpha=.10, color=color)
        if scenario == "sudden_shift":
            shift = int((trace.time.max() + 1) // 2)
            ax.axvline(shift, color="#111827", linestyle="--", linewidth=1, label="shift" if ax is axes[0][0] else None)
        ax.set_title(scenario.replace("_", " ").title())
        ax.set_xlabel("Periode")
        ax.set_ylabel(metric)
        ax.grid(alpha=.22)
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.03), frameon=False)
    fig.suptitle(title, y=1.10, fontsize=14, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=220, bbox_inches="tight")
    plt.close(fig)


def compute_recovery(trace, out_path):
    rows=[]
    sub=trace[trace.scenario == "sudden_shift"].copy()
    columns=["model","shift_time","pre_mean_nrmse","threshold_110pct","disrupted","recovery_time_periods","status"]
    if sub.empty:
        pd.DataFrame(columns=columns).to_csv(out_path,index=False)
        return pd.DataFrame()
    shift=int((sub.time.max()+1)//2)
    means=sub.groupby(["model","time"],as_index=False).nrmse.mean()
    for model in sorted(means.model.unique()):
        z=means[means.model==model].sort_values("time")
        pre=z[z.time<shift].nrmse
        pre_mean=float(pre.mean()) if len(pre) else np.nan
        threshold=pre_mean*1.10 if np.isfinite(pre_mean) else np.nan
        post=z[z.time>=shift].reset_index(drop=True)
        disrupted=bool(len(post) and np.isfinite(threshold) and post.loc[0,"nrmse"] > threshold)
        recovery=np.nan
        status="not_disrupted" if not disrupted else "not_recovered_within_observed_horizon"
        if disrupted:
            for i in range(max(0,len(post)-1)):
                if post.loc[i,"nrmse"] <= threshold and post.loc[i+1,"nrmse"] <= threshold:
                    recovery=int(post.loc[i,"time"]-shift); status="recovered"; break
        rows.append({"model":model,"shift_time":shift,"pre_mean_nrmse":pre_mean,
                     "threshold_110pct":threshold,"disrupted":disrupted,
                     "recovery_time_periods":recovery,"status":status})
    out=pd.DataFrame(rows); out.to_csv(out_path,index=False); return out


def _holm_adjust(pvalues):
    p = np.asarray(pvalues, dtype=float)
    order = np.argsort(p)
    adjusted = np.empty_like(p)
    m = len(p)
    running = 0.0
    for rank, idx in enumerate(order):
        value = min(1.0, (m-rank)*p[idx])
        running = max(running, value)
        adjusted[idx] = running
    return adjusted


def make_analysis(results_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    metrics_path=os.path.join(results_dir,"metrics_long.csv")
    trace_path=os.path.join(results_dir,"trace.csv")
    effect=compute_effect_sizes(metrics_path, os.path.join(out_dir,"effect_sizes.csv"))
    comp_path=os.path.join(results_dir,"comparisons.csv")
    if os.path.exists(comp_path):
        comp=pd.read_csv(comp_path)
        if not comp.empty and "p_value" in comp.columns:
            comp["holm_p_value"]=np.nan
            for _, idx in comp.groupby(["scenario","metric"], sort=False).groups.items():
                comp.loc[idx,"holm_p_value"]=_holm_adjust(comp.loc[idx,"p_value"].to_numpy())
        comp.to_csv(os.path.join(out_dir,"comparisons_with_holm.csv"),index=False)
    trace=pd.read_csv(trace_path)
    scenarios=[s for s in ["gradual_drift","sudden_shift"] if s in trace.scenario.unique()]
    if scenarios:
        _plot_metric(trace,"nrmse",os.path.join(out_dir,"figure_temporal_nrmse.png"),scenarios,"Temporal NRMSE")
        _plot_metric(trace,"ndcg_at_k",os.path.join(out_dir,"figure_temporal_ndcg.png"),scenarios,"Temporal NDCG@k")
        _plot_metric(trace,"spearman",os.path.join(out_dir,"figure_temporal_spearman.png"),scenarios,"Temporal Spearman")
    recovery=compute_recovery(trace, os.path.join(out_dir,"recovery_summary.csv"))
    with open(os.path.join(out_dir,"analysis_notes.md"),"w",encoding="utf-8") as f:
        f.write("# Article analysis outputs\n\n")
        f.write("Effect sizes use replicate-level means as the inferential unit. Negative Cohen's d is favorable for NRMSE; positive Cohen's d is favorable for ranking metrics.\n\n")
        f.write("comparisons_with_holm.csv applies Holm correction within each scenario and metric family. Use adjusted p-values for claims involving multiple baselines.\n\n")
        f.write("Recovery is defined only for models that are demonstrably disrupted at the shift, followed by two consecutive post-shift periods with mean NRMSE no more than 10% above the pre-shift mean. Models that were not disrupted are marked not_disrupted, not recovery_time=0.\n")
    return {"effect_rows":len(effect),"recovery_rows":len(recovery),"out_dir":out_dir}

if __name__ == "__main__":
    p=argparse.ArgumentParser(); p.add_argument("--results",required=True); p.add_argument("--out",required=True)
    a=p.parse_args(); print(json.dumps(make_analysis(a.results,a.out),indent=2))

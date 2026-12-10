"""Formal ablation runner for membership count and GA fitness variants."""
from __future__ import annotations
import argparse, json, os, time
import numpy as np
import pandas as pd
from .data import generate_synthetic
from .metrics import metric_dict
from .models import StandardANFIS, GAANFIS
from .article_analysis import cohens_d_paired


def run_ablation(n_entities=200, n_periods=12, repetitions=3, warmup=3, window=5,
                 population=12, generations=15, scenarios=None, seed=20260919, top_k=20, out_dir="results/ablation"):
    scenarios = scenarios or ["gradual_drift", "sudden_shift", "nonlinear_noise"]
    variants = [
        ("Adaptive ANFIS-mfs2", "anfis", 2, "none"),
        ("Adaptive GA-ANFIS-mfs2-error-rank", "ga", 2, "error_rank"),
        ("Adaptive GA-ANFIS-mfs2-error-only", "ga", 2, "error_only"),
        ("Adaptive GA-ANFIS-mfs3-error-rank", "ga", 3, "error_rank"),
    ]
    rows=[]
    for sidx, scenario in enumerate(scenarios):
        for rep in range(repetitions):
            run_seed=seed+sidx*1000+rep
            df=generate_synthetic(n_entities,n_periods,5,scenario,run_seed)
            cols=["c1","c2","c3","c4","c5"]
            for t in range(warmup,n_periods):
                train=df[(df.time<t)&(df.time>=max(0,t-window))]
                test=df[df.time==t]
                Xtr,ytr=train[cols].to_numpy(),train.target_score.to_numpy()
                Xte,yte=test[cols].to_numpy(),test.target_score.to_numpy()
                for name,kind,mfs,fitness in variants:
                    start=time.perf_counter()
                    if kind=="anfis":
                        model=StandardANFIS(mfs=mfs)
                    else:
                        model=GAANFIS(mfs=mfs,fitness_mode=fitness,population_size=population,
                                       generations=generations,seed=run_seed+t)
                    model.fit(Xtr,ytr); pred=model.predict(Xte)
                    elapsed=time.perf_counter()-start
                    for metric,value in metric_dict(yte,pred,top_k).items():
                        rows.append({"scenario":scenario,"rep":rep,"seed":run_seed,"time":t,
                                     "model":name,"metric":metric,"value":float(value),
                                     "mfs":mfs,"fitness_mode":fitness,"fit_seconds":elapsed,
                                     "n_rules":mfs**5})
    os.makedirs(out_dir,exist_ok=True)
    long=pd.DataFrame(rows)
    long.to_csv(os.path.join(out_dir,"ablation_long.csv"),index=False)
    agg=long.groupby(["scenario","model","metric","mfs","fitness_mode","n_rules"],as_index=False).value.agg(["mean","std","count"]).reset_index()
    agg["ci95"]=1.96*agg["std"].fillna(0)/np.sqrt(agg["count"].clip(lower=1))
    agg.to_csv(os.path.join(out_dir,"ablation_aggregate.csv"),index=False)
    effect_rows=[]
    for scenario in scenarios:
        for metric in ["nrmse","ndcg_at_k","spearman","kendall"]:
            z=long[(long.scenario==scenario)&(long.metric==metric)].pivot_table(index=["rep","time"],columns="model",values="value",aggfunc="mean")
            if "Adaptive GA-ANFIS-mfs2-error-rank" not in z.columns: continue
            repmean=z.groupby(level="rep").mean(numeric_only=True)
            for baseline in [c for c in repmean.columns if c!="Adaptive GA-ANFIS-mfs2-error-rank"]:
                pair=repmean[["Adaptive GA-ANFIS-mfs2-error-rank",baseline]].dropna()
                if len(pair)==0: continue
                stats=cohens_d_paired(pair.iloc[:,0],pair.iloc[:,1])
                effect_rows.append({"scenario":scenario,"metric":metric,
                                    "adaptive":"Adaptive GA-ANFIS-mfs2-error-rank",
                                    "baseline":baseline,**stats})
    effects=pd.DataFrame(effect_rows); effects.to_csv(os.path.join(out_dir,"ablation_effect_sizes.csv"),index=False)
    with open(os.path.join(out_dir,"ablation_config.json"),"w") as f:
        json.dump({"n_entities":n_entities,"n_periods":n_periods,"repetitions":repetitions,
                   "warmup":warmup,"window":window,"population":population,"generations":generations,
                   "scenarios":scenarios,"seed":seed,"top_k":top_k},f,indent=2)
    return {"rows":len(long),"aggregate_rows":len(agg),"effect_rows":len(effects),"out_dir":out_dir}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--out',default='results/ablation'); p.add_argument('--n',type=int,default=200)
    p.add_argument('--periods',type=int,default=12); p.add_argument('--reps',type=int,default=3)
    p.add_argument('--population',type=int,default=12); p.add_argument('--generations',type=int,default=15)
    a=p.parse_args(); print(json.dumps(run_ablation(n_entities=a.n,n_periods=a.periods,repetitions=a.reps,
        population=a.population,generations=a.generations,out_dir=a.out),indent=2))

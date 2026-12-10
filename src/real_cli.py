"""Run the temporal evaluation on a real longitudinal CSV.
CSV columns: entity_id,time,c1,c2,c3,c4,c5,target_score.
"""
import argparse, os
import pandas as pd
from .config import ExperimentConfig
from .data import load_longitudinal_csv
from .models import SAWModel, WPModel, StandardANFIS, GAANFIS
from .metrics import metric_dict

def run_real(path, out, cfg):
    df, feature_cols, target_col = load_longitudinal_csv(path, target_col='target_score')
    times = sorted(df.time.unique())
    rows=[]
    for idx, t in enumerate(times):
        if idx < cfg.warmup_periods: continue
        train_times=times[max(0,idx-cfg.window_periods):idx]
        tr=df[df.time.isin(train_times)]; te=df[df.time==t]
        Xtr,ytr=tr[feature_cols].to_numpy(),tr[target_col].to_numpy()
        Xte,yte=te[feature_cols].to_numpy(),te[target_col].to_numpy()
        models={
            'SAW':SAWModel(), 'WP':WPModel(),
            'ANFIS-standard':StandardANFIS(ridge_lambda=cfg.ridge_lambda),
            'Adaptive GA-ANFIS':GAANFIS(population_size=cfg.population_size,generations=cfg.generations,
                crossover_rate=cfg.crossover_rate,mutation_rate=cfg.mutation_rate,
                ridge_lambda=cfg.ridge_lambda,seed=cfg.seed+idx),
        }
        for name,m in models.items():
            m.fit(Xtr,ytr); pred=m.predict(Xte); md=metric_dict(yte,pred,cfg.top_k)
            for metric,value in md.items(): rows.append({'time':t,'model':name,'metric':metric,'value':value})
    os.makedirs(out,exist_ok=True)
    result=pd.DataFrame(rows)
    result.to_csv(os.path.join(out,'real_metrics_long.csv'),index=False)
    agg=result.groupby(['model','metric'],as_index=False).value.agg(['mean','std','count']).reset_index()
    agg['ci95']=1.96*agg['std'].fillna(0)/(agg['count'].clip(lower=1)**0.5)
    agg.to_csv(os.path.join(out,'real_aggregate.csv'),index=False)
    print(f'Loaded {len(df)} rows, {len(times)} periods; wrote {out}')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--csv',required=True); p.add_argument('--out',default='results/real')
    p.add_argument('--warmup',type=int,default=3); p.add_argument('--window',type=int,default=5)
    p.add_argument('--population',type=int,default=24); p.add_argument('--generations',type=int,default=30)
    a=p.parse_args(); cfg=ExperimentConfig(warmup_periods=a.warmup,window_periods=a.window,population_size=a.population,generations=a.generations)
    run_real(a.csv,a.out,cfg)

from __future__ import annotations
import argparse, json, os
from datetime import datetime, timezone
import pandas as pd

def make_package(results_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    agg_path=os.path.join(results_dir,'aggregate.csv')
    if not os.path.exists(agg_path):
        # Real runner uses real_aggregate.csv.
        agg_path=os.path.join(results_dir,'real_aggregate.csv')
    agg=pd.read_csv(agg_path)
    agg.to_csv(os.path.join(out_dir,'table_metric_summary.csv'),index=False)
    best=[]
    group_cols = ['scenario','metric'] if 'scenario' in agg.columns else ['metric']
    for key,g in agg.groupby(group_cols):
        metric = key[-1] if isinstance(key, tuple) else key
        ascending=metric in ['mae','rmse','nrmse','inference_seconds']
        row=g.sort_values('mean',ascending=ascending).iloc[0].to_dict()
        best.append(row)
    best_df=pd.DataFrame(best); best_df.to_csv(os.path.join(out_dir,'table_best_model_by_metric.csv'),index=False)
    comp_path=os.path.join(results_dir,'comparisons.csv')
    if os.path.exists(comp_path): pd.read_csv(comp_path).to_csv(os.path.join(out_dir,'table_paired_comparisons.csv'),index=False)
    manifest={
        'generated_at_utc':datetime.now(timezone.utc).isoformat(),
        'results_dir':os.path.abspath(results_dir),
        'files_used':sorted(os.listdir(results_dir)),
        'note':'Evidence tables are descriptive outputs. Statistical and domain conclusions require inspection of temporal splits, labels, and assumptions.'
    }
    with open(os.path.join(out_dir,'reproducibility_manifest.json'),'w',encoding='utf-8') as f: json.dump(manifest,f,indent=2)
    md=['# Article evidence package','',f'Source results: `{os.path.abspath(results_dir)}`','',
        '## Interpretation guardrails','',
        '- Use these tables as evidence, not as an automatic claim of superiority.',
        '- Verify temporal split, target provenance, and absence of leakage.',
        '- Report mean, standard deviation, CI95, effect size, and practical significance.',
        '- Separate synthetic benchmark findings from real-data findings.', '',
        '## Generated files','',
        '- `table_metric_summary.csv`: aggregate metrics.',
        '- `table_best_model_by_metric.csv`: best model by scenario and metric.',
        '- `table_paired_comparisons.csv`: paired permutation comparisons when available.',
        '- `reproducibility_manifest.json`: provenance and file list.']
    with open(os.path.join(out_dir,'README.md'),'w',encoding='utf-8') as f: f.write('\n'.join(md)+'\n')
    return {'out_dir':out_dir,'files':sorted(os.listdir(out_dir))}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--results',required=True); p.add_argument('--out',required=True)
    a=p.parse_args(); print(json.dumps(make_package(a.results,a.out),indent=2))

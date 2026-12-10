from __future__ import annotations
import math
import numpy as np

def _rankdata(a):
    a = np.asarray(a, dtype=float)
    order = np.argsort(a, kind="mergesort")
    ranks = np.empty(len(a), dtype=float)
    i = 0
    while i < len(a):
        j = i + 1
        while j < len(a) and a[order[j]] == a[order[i]]:
            j += 1
        ranks[order[i:j]] = (i + j - 1) / 2.0 + 1.0
        i = j
    return ranks

def spearman(y_true, y_pred):
    a, b = _rankdata(y_true), _rankdata(y_pred)
    if np.std(a) == 0 or np.std(b) == 0:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])

def kendall_tau(y_true, y_pred):
    a, b = np.asarray(y_true), np.asarray(y_pred)
    concordant = discordant = ties = 0
    for i in range(len(a)):
        da = a[i+1:] - a[i]
        db = b[i+1:] - b[i]
        prod = da * db
        concordant += int(np.sum(prod > 0))
        discordant += int(np.sum(prod < 0))
        ties += int(np.sum(prod == 0))
    denom = concordant + discordant
    return float((concordant - discordant) / denom) if denom else 0.0

def ndcg_at_k(y_true, y_pred, k=20):
    k = min(k, len(y_true))
    true_order = np.argsort(-np.asarray(y_true))[:k]
    pred_order = np.argsort(-np.asarray(y_pred))[:k]
    gains = np.asarray(y_true)[pred_order]
    discounts = 1.0 / np.log2(np.arange(2, k + 2))
    dcg = float(np.sum(gains * discounts))
    ideal_gains = np.asarray(y_true)[true_order]
    idcg = float(np.sum(ideal_gains * discounts))
    return dcg / idcg if idcg > 0 else 0.0

def precision_at_k(y_true, y_pred, k=20):
    k = min(k, len(y_true))
    true_top = set(np.argsort(-np.asarray(y_true))[:k])
    pred_top = set(np.argsort(-np.asarray(y_pred))[:k])
    return len(true_top & pred_top) / max(k, 1)

def rank_stability(previous_pred, current_pred):
    return spearman(previous_pred, current_pred)

def metric_dict(y_true, y_pred, top_k=20):
    y_true, y_pred = np.asarray(y_true, dtype=float), np.asarray(y_pred, dtype=float)
    err = y_pred - y_true
    nrmse = float(np.sqrt(np.mean(err ** 2)) / max(np.ptp(y_true), 1e-8))
    return {
        "mae": float(np.mean(np.abs(err))),
        "rmse": float(np.sqrt(np.mean(err ** 2))),
        "nrmse": nrmse,
        "spearman": spearman(y_true, y_pred),
        "kendall": kendall_tau(y_true, y_pred),
        "ndcg_at_k": ndcg_at_k(y_true, y_pred, top_k),
        "precision_at_k": precision_at_k(y_true, y_pred, top_k),
    }

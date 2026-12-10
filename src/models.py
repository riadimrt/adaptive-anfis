from __future__ import annotations
from itertools import product
import time
import numpy as np
from .metrics import ndcg_at_k

class SAWModel:
    name = "SAW"
    def __init__(self, weights=None):
        self.weights = np.asarray(weights if weights is not None else [0.30,0.20,0.20,0.15,0.15], dtype=float)
        self.weights = self.weights / self.weights.sum()
    def fit(self, X, y=None): return self
    def predict(self, X): return np.clip(np.asarray(X) @ self.weights, 0, 1)

class WPModel:
    name = "WP"
    def __init__(self, weights=None):
        self.weights = np.asarray(weights if weights is not None else [0.30,0.20,0.20,0.15,0.15], dtype=float)
        self.weights = self.weights / self.weights.sum()
    def fit(self, X, y=None): return self
    def predict(self, X):
        X = np.clip(np.asarray(X), 1e-6, 1.0)
        raw = np.exp(np.log(X) @ self.weights)
        return np.clip(raw, 0, 1)

class ANFISCore:
    def __init__(self, n_features=5, mfs=2, ridge_lambda=1e-3):
        self.n_features = n_features
        self.mfs = mfs
        self.ridge_lambda = ridge_lambda
        self.rules = list(product(range(mfs), repeat=n_features))
        self.n_rules = len(self.rules)
        self.genome_dim = n_features * mfs * 2
        self.genes_ = None
        self.consequents_ = None

    def _decode(self, genes):
        g = np.asarray(genes).reshape(self.n_features, self.mfs, 2)
        centers = 1 / (1 + np.exp(-g[:, :, 0]))
        sigmas = np.exp(g[:, :, 1])
        sigmas = np.clip(sigmas, 0.03, 1.5)
        return centers, sigmas

    def _membership(self, X, genes):
        centers, sigmas = self._decode(genes)
        n = X.shape[0]
        mu = np.empty((n, self.n_features, self.mfs))
        for j in range(self.n_features):
            for m in range(self.mfs):
                mu[:, j, m] = np.exp(-0.5 * ((X[:, j] - centers[j,m]) / sigmas[j,m]) ** 2)
        fire = np.empty((n, self.n_rules))
        for r, rule in enumerate(self.rules):
            value = np.ones(n)
            for j, m in enumerate(rule):
                value *= mu[:, j, m]
            fire[:, r] = value
        return fire / (fire.sum(axis=1, keepdims=True) + 1e-10)

    def _design(self, X, genes):
        norm_fire = self._membership(X, genes)
        aug = np.column_stack([np.ones(len(X)), X])
        blocks = [norm_fire[:, r:r+1] * aug for r in range(self.n_rules)]
        return np.concatenate(blocks, axis=1)

    def fit_consequents(self, X, y, genes):
        A = self._design(X, genes)
        reg = self.ridge_lambda * np.eye(A.shape[1])
        self.consequents_ = np.linalg.solve(A.T @ A + reg, A.T @ y)
        self.genes_ = np.asarray(genes).copy()
        return self

    def predict(self, X):
        if self.genes_ is None or self.consequents_ is None:
            raise RuntimeError("Model has not been fitted")
        return self._design(np.asarray(X), self.genes_) @ self.consequents_

class StandardANFIS:
    name = "ANFIS-standard"
    def __init__(self, n_features=5, mfs=2, ridge_lambda=1e-3):
        self.mfs = mfs
        self.core = ANFISCore(n_features=n_features, mfs=mfs, ridge_lambda=ridge_lambda)
    def fit(self, X, y=None):
        X = np.asarray(X); y = np.asarray(y)
        centers = np.zeros((self.core.n_features, self.mfs)); sigmas = np.zeros_like(centers)
        quantiles = np.linspace(0.15, 0.85, self.mfs)
        for j in range(self.core.n_features):
            centers[j] = np.quantile(X[:,j], quantiles)
            sigmas[j] = max(np.std(X[:,j]) * (0.8 if self.mfs == 2 else 0.65), 0.05)
        genes = np.zeros(self.core.genome_dim)
        raw_centers = np.log(centers / np.clip(1-centers, 1e-6, 1))
        raw_sigma = np.log(sigmas)
        reshaped = genes.reshape(self.core.n_features, self.mfs, 2)
        reshaped[:,:,0] = raw_centers
        reshaped[:,:,1] = raw_sigma
        self.core.fit_consequents(X, y, genes)
        return self
    def predict(self, X): return np.clip(self.core.predict(X), 0, 1)

class GAANFIS:
    name = "GA-ANFIS"
    def __init__(self, n_features=5, mfs=2, fitness_mode="error_rank", population_size=24, generations=30,
                 crossover_rate=0.8, mutation_rate=0.12, ridge_lambda=1e-3, seed=1):
        self.mfs = mfs
        self.fitness_mode = fitness_mode
        self.core = ANFISCore(n_features=n_features, mfs=mfs, ridge_lambda=ridge_lambda)
        self.population_size = population_size
        self.generations = generations
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        self.seed = seed
        self.best_fitness_ = None
        self.history_ = []
        self.fit_seconds_ = None

    def _initial_population(self, rng):
        pop = rng.normal(0, 1, size=(self.population_size, self.core.genome_dim))
        centers = np.linspace(0.10, 0.90, self.mfs)
        raw_centers = np.log(centers / (1-centers))
        for p in range(self.population_size):
            g = pop[p].reshape(self.core.n_features, self.mfs, 2)
            g[:,:,0] = raw_centers[None, :] + rng.normal(0,0.35,(self.core.n_features,self.mfs))
            g[:,:,1] = np.log(0.10) + rng.normal(0,0.25,(self.core.n_features,self.mfs))
        return pop

    def _fitness(self, genes, X_fit, y_fit, X_val, y_val, top_k):
        try:
            core = ANFISCore(n_features=self.core.n_features, mfs=self.mfs, ridge_lambda=self.core.ridge_lambda)
            core.fit_consequents(X_fit, y_fit, genes)
            pred = np.clip(core.predict(X_val), 0, 1)
            nrmse = np.sqrt(np.mean((pred-y_val)**2)) / max(np.ptp(y_val), 1e-8)
            ndcg_loss = 1.0 - ndcg_at_k(y_val, pred, top_k)
            centers, sigmas = core._decode(genes)
            complexity = float(np.mean(sigmas)) * 0.001
            if self.fitness_mode == "error_only":
                return float(nrmse + complexity)
            if self.fitness_mode == "rank_only":
                return float(ndcg_loss + complexity)
            return float(0.60*nrmse + 0.40*ndcg_loss + complexity)
        except (np.linalg.LinAlgError, ValueError):
            return 1e9

    def fit(self, X, y, top_k=20):
        start = time.perf_counter()
        X, y = np.asarray(X), np.asarray(y)
        rng = np.random.default_rng(self.seed)
        val_n = max(1, int(len(X)*0.20))
        split = max(1, len(X)-val_n)
        X_fit, y_fit, X_val, y_val = X[:split], y[:split], X[split:], y[split:]
        pop = self._initial_population(rng)
        best = None; best_score = 1e9
        self.history_ = []
        for _ in range(self.generations):
            scores = np.array([self._fitness(g, X_fit, y_fit, X_val, y_val, top_k) for g in pop])
            order = np.argsort(scores)
            pop, scores = pop[order], scores[order]
            if scores[0] < best_score:
                best_score = float(scores[0]); best = pop[0].copy()
            self.history_.append(best_score)
            next_pop = [pop[0].copy(), pop[1].copy()]
            while len(next_pop) < self.population_size:
                def tournament():
                    idx = rng.integers(0, self.population_size, size=3)
                    return pop[idx[np.argmin(scores[idx])]].copy()
                p1, p2 = tournament(), tournament()
                child = p1.copy()
                if rng.random() < self.crossover_rate:
                    mask = rng.random(self.core.genome_dim) < 0.5
                    child[mask] = p2[mask]
                mut = rng.random(self.core.genome_dim) < self.mutation_rate
                child[mut] += rng.normal(0, 0.20, size=mut.sum())
                next_pop.append(child)
            pop = np.asarray(next_pop)
        self.core.fit_consequents(X, y, best)
        self.best_fitness_ = best_score
        self.fit_seconds_ = time.perf_counter() - start
        return self

    def predict(self, X):
        return np.clip(self.core.predict(X), 0, 1)

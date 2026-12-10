from dataclasses import dataclass, asdict
from typing import List

@dataclass
class ExperimentConfig:
    n_entities: int = 300
    n_periods: int = 12
    n_criteria: int = 5
    warmup_periods: int = 3
    window_periods: int = 5
    population_size: int = 24
    generations: int = 30
    crossover_rate: float = 0.8
    mutation_rate: float = 0.12
    ridge_lambda: float = 1e-3
    repetitions: int = 3
    scenarios: List[str] = None
    top_k: int = 20
    seed: int = 20260919

    def __post_init__(self):
        if self.scenarios is None:
            self.scenarios = ["stationary", "gradual_drift", "sudden_shift", "nonlinear_noise"]

    def to_dict(self):
        return asdict(self)

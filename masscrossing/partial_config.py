"""Configuration for the entropy-regularized partial pairing solver."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class PartialConfig:
    epsilon: float
    tolerance: float = 1e-8
    max_iterations: int = 5000

    def __post_init__(self):
        if not isfinite(self.epsilon) or self.epsilon <= 0 or not 0 < self.tolerance < 1:
            raise ValueError('invalid epsilon or tolerance')
        if type(self.max_iterations) is not int or self.max_iterations < 1:
            raise ValueError('iteration cap must be positive')

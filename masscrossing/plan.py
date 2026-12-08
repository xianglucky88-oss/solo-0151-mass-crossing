from dataclasses import dataclass
from .progress import Progress

@dataclass(frozen=True)
class Plan:
    coupling: tuple[tuple[float, ...], ...]
    progress: Progress
    movement_cost: float
    regularized_cost: float

    def require_converged(self):
        if not self.progress.converged:
            raise ValueError('transport did not meet marginal tolerance')

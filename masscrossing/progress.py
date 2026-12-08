from dataclasses import dataclass

@dataclass(frozen=True)
class Progress:
    iterations: int
    row_error: float
    column_error: float
    tolerance: float

    @property
    def converged(self):
        return max(self.row_error,self.column_error) <= self.tolerance

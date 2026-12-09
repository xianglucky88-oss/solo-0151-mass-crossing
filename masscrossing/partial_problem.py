"""Problem description for raw-mass partial pairing.

The route matrix ``costs`` is the per-unit-mass freight rate on every
source-target route (square Euclidean distance by default).  ``retention_rates``
prices every unit of source mass that is not sent and ``shortage_rates``
prices every unit of target demand that is not received.  All three rate
families are billed per unit of original mass.
"""
from dataclasses import dataclass

from .cost import costs, squared
from .raw import RawCloud, as_raw_cloud, rate_vector


@dataclass(frozen=True)
class PartialProblem:
    source: RawCloud
    target: RawCloud
    costs: tuple[tuple[float, ...], ...]
    retention_rates: tuple[float, ...]
    shortage_rates: tuple[float, ...]

    def __post_init__(self):
        source = as_raw_cloud(self.source)
        target = as_raw_cloud(self.target)
        object.__setattr__(self, 'source', source)
        object.__setattr__(self, 'target', target)
        n = len(source.points)
        m = len(target.points)
        object.__setattr__(self, 'costs', costs(self.costs, n, m))
        object.__setattr__(
            self, 'retention_rates',
            rate_vector(self.retention_rates, n, 'retention rate'))
        object.__setattr__(
            self, 'shortage_rates',
            rate_vector(self.shortage_rates, m, 'shortage rate'))

    @classmethod
    def from_raw_clouds(cls, source, target, retention_rates=0.0,
                        shortage_rates=0.0):
        """Build a partial problem with square-distance route rates."""
        source = as_raw_cloud(source)
        target = as_raw_cloud(target)
        matrix = tuple(
            tuple(squared(x, y) for y in target.points)
            for x in source.points)
        return cls(source, target, matrix, retention_rates, shortage_rates)


def from_raw_clouds(source, target, retention_rates=0.0, shortage_rates=0.0):
    """Functional constructor for :class:`PartialProblem`."""
    return PartialProblem.from_raw_clouds(
        source, target, retention_rates, shortage_rates)


# Descriptive aliases for the same construction entry point.
partial_problem = from_raw_clouds

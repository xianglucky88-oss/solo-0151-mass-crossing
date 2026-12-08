from dataclasses import dataclass
from .cloud import Cloud
from .cost import costs, squared

@dataclass(frozen=True)
class Problem:
    source: Cloud
    target: Cloud
    costs: tuple[tuple[float, ...], ...]

    def __post_init__(self):
        object.__setattr__(self, 'costs', costs(self.costs, len(self.source.points), len(self.target.points)))

def from_clouds(source, target):
    return Problem(source, target, tuple(tuple(squared(x,y) for y in target.points) for x in source.points))

from dataclasses import dataclass
from .coordinates import coordinates
from .mass import normalize

@dataclass(frozen=True)
class Cloud:
    points: tuple[tuple[float, ...], ...]
    weights: tuple[float, ...]

    def __post_init__(self):
        points = coordinates(self.points)
        weights = normalize(self.weights)
        if len(points) != len(weights):
            raise ValueError('point count must equal weight count')
        object.__setattr__(self, 'points', points)
        object.__setattr__(self, 'weights', weights)

from dataclasses import dataclass
from math import log

@dataclass(frozen=True)
class ActiveMass:
    indices: tuple[int, ...]
    logarithms: tuple[float, ...]
    size: int

def support(weights):
    kept = tuple(i for i,value in enumerate(weights) if value > 0)
    return ActiveMass(kept, tuple(log(weights[i]) for i in kept), len(weights))

from math import fsum
from .conditional import conditionals

def map_source(plan, target_points):
    plan.require_converged()
    from .coordinates import coordinates
    points = coordinates(target_points)
    if len(points) != len(plan.coupling[0]):
        raise ValueError('target geometry does not match plan')
    columns = tuple(zip(*points))
    result = []
    for weights in conditionals(plan.coupling):
        result.append(None if weights is None else tuple(fsum(a*w for a,w in zip(col,weights)) for col in columns))
    return tuple(result)

from math import fsum, isfinite
from .conditional import conditionals

def project(plan, attributes):
    plan.require_converged()
    values = tuple(map(float,attributes))
    if len(values) != len(plan.coupling) or not all(map(isfinite,values)):
        raise ValueError('one finite attribute per source point required')
    return tuple(None if weights is None else fsum(a*w for a,w in zip(values,weights))
                 for weights in conditionals(zip(*plan.coupling)))

from math import fsum
from .marginals import marginals
from .transfer import project

def attribute_balance(plan, source, values):
    values = tuple(values)
    mapped = project(plan,values)
    _, cols = marginals(plan.coupling)
    if len(source.weights) != len(values):
        raise ValueError('source size differs from plan')
    before = fsum(w*v for w,v in zip(source.weights,values))
    after = fsum(w*v for w,v in zip(cols,mapped) if v is not None)
    return before,after,abs(before-after)

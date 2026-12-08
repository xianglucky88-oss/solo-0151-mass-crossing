from .problem import from_clouds
from .solve import solve

def divergence(source, target, config):
    cross = solve(from_clouds(source,target),config)
    first = solve(from_clouds(source,source),config)
    second = solve(from_clouds(target,target),config)
    for plan in (cross,first,second):
        plan.require_converged()
    return cross.regularized_cost - first.regularized_cost/2 - second.regularized_cost/2

from itertools import islice
from .active import support
from .density import density
from .dual import updates
from .energy import energy
from .kernel import log_kernel
from .plan import Plan
from .progress import Progress
from .residual import residual
from .scatter import scatter

def solve(problem, config):
    source = support(problem.source.weights)
    target = support(problem.target.weights)
    kernel = log_kernel(problem.costs,source,target,config.epsilon)
    for step,(left,right) in enumerate(islice(updates(kernel,source,target),config.max_iterations),1):
        partial = density(kernel,left,right)
        progress = Progress(step,*residual(partial,source,target),config.tolerance)
        if progress.converged:
            break
    matrix = scatter(partial,source,target)
    return Plan(matrix,progress,*energy(matrix,problem.costs,config.epsilon))

from .problem import Problem

def reverse(problem):
    return Problem(problem.target,problem.source,tuple(zip(*problem.costs)))

from dataclasses import replace
from .solve import solve

def sweep(problem, config, temperatures):
    return tuple((value,solve(problem,replace(config,epsilon=value))) for value in temperatures)

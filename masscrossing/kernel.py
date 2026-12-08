from math import isfinite

def log_kernel(costs, source, target, epsilon):
    kernel = tuple(tuple(-costs[i][j]/epsilon for j in target.indices) for i in source.indices)
    if any(not isfinite(x) for row in kernel for x in row):
        raise ValueError('cost to temperature ratio exceeds float range')
    return kernel

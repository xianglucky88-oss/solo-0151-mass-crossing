from math import exp
from .marginals import marginals, l1_error

def residual(matrix, source, target):
    rows, cols = marginals(matrix)
    return (l1_error(rows, map(exp,source.logarithms)), l1_error(cols, map(exp,target.logarithms)))

from math import fsum, isfinite

def squared(left, right):
    if len(left) != len(right):
        raise ValueError('point dimensions differ')
    return fsum((a-b)*(a-b) for a,b in zip(left,right))

def costs(matrix, rows, cols):
    result = tuple(tuple(map(float, row)) for row in matrix)
    if len(result) != rows or any(len(row) != cols for row in result):
        raise ValueError('cost matrix dimension mismatch')
    if any(not isfinite(x) or x < 0 for row in result for x in row):
        raise ValueError('costs must be finite and nonnegative')
    return result

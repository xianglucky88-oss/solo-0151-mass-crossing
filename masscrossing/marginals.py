from math import fsum

def marginals(matrix):
    return tuple(fsum(row) for row in matrix), tuple(fsum(col) for col in zip(*matrix))

def l1_error(found, expected):
    return fsum(abs(a-b) for a,b in zip(found,expected))

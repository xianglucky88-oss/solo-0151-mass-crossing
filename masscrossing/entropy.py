from math import fsum, log

def entropy(matrix):
    return -fsum(value*log(value) for row in matrix for value in row if value > 0)

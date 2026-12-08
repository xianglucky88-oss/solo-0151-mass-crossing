from math import exp

def density(kernel, left, right):
    return tuple(tuple(exp((cost+u)+v) for cost,v in zip(row,right))
                 for u,row in zip(left,kernel))

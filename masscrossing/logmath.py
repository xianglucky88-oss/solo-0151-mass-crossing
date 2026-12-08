from math import exp, fsum, log

def logsumexp(items):
    values = tuple(items)
    top = max(values)
    return top + log(fsum(exp(x-top) for x in values))

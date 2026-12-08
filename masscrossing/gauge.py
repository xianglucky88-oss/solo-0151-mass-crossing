from math import isfinite

def recenter(left, right):
    shift = left[0]
    new = tuple(x-shift for x in left), tuple(x+shift for x in right)
    if any(not isfinite(value) for side in new for value in side):
        raise ArithmeticError('dual potentials exceed float range')
    return new

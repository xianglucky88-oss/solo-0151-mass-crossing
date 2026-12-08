from math import fsum, isfinite

def normalize(weights):
    values = tuple(map(float, weights))
    if not values or any(not isfinite(w) or w < 0 for w in values) or max(values) == 0:
        raise ValueError('mass must be finite, nonnegative and have positive total')
    largest = max(values)
    scaled = tuple(w/largest for w in values)
    total = fsum(scaled)
    result = tuple(w/total for w in scaled)
    if any(old > 0 and new == 0 for old, new in zip(values, result)):
        raise ValueError('mass range loses positive support')
    return result

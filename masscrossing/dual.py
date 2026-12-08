from .gauge import recenter
from .scale import potential

def updates(kernel, source, target):
    columns = tuple(zip(*kernel))
    right = (0.0,) * len(columns)
    while True:
        left = potential(kernel, source.logarithms, right)
        right = potential(columns, target.logarithms, left)
        left, right = recenter(left,right)
        yield left,right

from math import fsum
from .entropy import entropy

def energy(coupling, costs, epsilon):
    movement = fsum(weight*cost for row, prices in zip(coupling,costs) for weight,cost in zip(row,prices))
    spread = entropy(coupling)
    return movement, movement-epsilon*spread

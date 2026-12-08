from math import fsum
from .edges import edges

def retained_mass(plan, threshold):
    retained = edges(plan,threshold)
    retained_total = fsum(edge[2] for edge in retained)
    plan_total = fsum(weight for row in plan.coupling for weight in row)
    return retained, max(0.0,plan_total-retained_total)
